#!/usr/bin/env bash
# Use a disposable kind cluster and an isolated kubeconfig, including on developer machines.
set -euo pipefail
cd "$(dirname "$0")/.."
for tool in docker kind kubectl helm python3 curl diff; do
  command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 1; }
done
work=$(mktemp -d)
export KUBECONFIG="$work/config"
cluster="project-$(basename "$work" | tr '[:upper:]' '[:lower:]' | tr -cd 'a-z0-9')"
creation_started=false
forward_pid=""
cleanup() {
  if [[ -n "$forward_pid" ]]; then kill "$forward_pid" 2>/dev/null || true; fi
  if "$creation_started"; then
    if [[ ${1:-0} != 0 && -s "$KUBECONFIG" ]]; then
      kubectl get -A pods,deployments,services || true
    fi
    kind delete cluster --name "$cluster" || echo "Could not remove $cluster" >&2
  fi
  rm -rf "$work"
}
trap 'cleanup $?' EXIT
image=internal-report-service:local
docker build -t "$image" apps/internal-report-service
creation_started=true
kind create cluster --name "$cluster" --kubeconfig "$KUBECONFIG" --wait 120s \
  --image kindest/node:v1.35.8@sha256:07b2536e30b803ed61d1677a79df6115f798ce64c80f9e22f6ed45afd09323c0
kind load docker-image "$image" --name "$cluster"

request() {
  # Bind only to loopback and let the OS choose an unused port.
  kubectl -n "$1" port-forward --address 127.0.0.1 "service/$2" ":$3" >"$work/forward" 2>&1 &
  forward_pid=$!
  local port=""
  for _ in {1..30}; do
    port=$(sed -n 's/^Forwarding from 127[.]0[.]0[.]1:\([0-9]*\) .*/\1/p' "$work/forward")
    [[ -n "$port" ]] && break
    sleep 1
  done
  if [[ -z "$port" ]]; then cat "$work/forward" >&2; return 1; fi
  curl -fsS --max-time 10 --retry 3 "http://127.0.0.1:$port/$4" >"$work/body"
  kill "$forward_pid"
  wait "$forward_pid" || true
  forward_pid=""
}

kubectl label node "$cluster-control-plane" node-role.kubernetes.io/app=
app=gitops/apps/internal-report-service
kubectl apply -f "$app/namespace.yaml"
kubectl apply -f "$app/deployment.yaml" -f "$app/service.yaml"
kubectl -n report-service-lab rollout status deployment/internal-report-service --timeout=180s
request report-service-lab internal-report-service 80 health
grep -qx OK "$work/body"
request report-service-lab internal-report-service 80 ""
grep -q 'security_report.txt' "$work/body"

# EndpointSlice updates can lag behind Deployment readiness during scaling.
wait_for_backends() {
  local expected=$1 serving=$2 backends
  for _ in {1..30}; do
    backends=$(kubectl -n helm-study get endpointslices \
      -l kubernetes.io/service-name=hello-kubeadm -o json | python3 -c '
import json, sys
names = {
    endpoint["targetRef"]["name"]
    for item in json.load(sys.stdin)["items"]
    for endpoint in item["endpoints"]
    if endpoint.get("conditions", {}).get("ready") is True
    and endpoint.get("targetRef", {}).get("kind") == "Pod"
}
print("\n".join(sorted(names)))
')
    if [[ $(grep -c . <<<"$backends") == "$expected" ]] && grep -Fxq "$serving" <<<"$backends"; then
      printf 'Ready service backends:\n%s\n' "$backends"
      return 0
    fi
    sleep 1
  done
  printf 'Expected %s ready backends including %s. Found:\n%s\n' "$expected" "$serving" "$backends" >&2
  return 1
}

check() {
  local revision=$1 replicas=$2
  kubectl -n helm-study rollout status deployment/hello-kubeadm --timeout=120s
  kubectl -n helm-study wait --for="jsonpath={.status.readyReplicas}=$replicas" deployment/hello-kubeadm --timeout=120s
  helm history hello-kubeadm -n helm-study -o json | python3 -c '
import json, sys
last = json.load(sys.stdin)[-1]
if int(last["revision"]) != int(sys.argv[1]) or last["status"] != "deployed":
    raise SystemExit(f"Unexpected release state: {last}")
' "$revision"
  request helm-study hello-kubeadm 8080 hostname
  local pod
  pod=$(tr -d '\r\n' <"$work/body")
  [[ "$pod" == hello-kubeadm-* ]]
  kubectl -n helm-study wait --for=condition=Ready "pod/$pod" --timeout=30s
  wait_for_backends "$replicas" "$pod"
  helm get manifest hello-kubeadm -n helm-study --revision "$revision" >"$work/revision-$revision.yaml"
  echo "$3 revision=$revision ready=$replicas pod=$pod"
  if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
    printf '| %s | %s | %s | %s |\n' "$3" "$revision" "$replicas" "$pod" >> "$GITHUB_STEP_SUMMARY"
  fi
}
if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
  printf '### hello-kubeadm\n\n| Operation | Revision | Ready pods and endpoints | Responding pod |\n| --- | --- | --- | --- |\n' >> "$GITHUB_STEP_SUMMARY"
fi
chart=gitops/apps/hello-kubeadm
helm install hello-kubeadm "$chart" -n helm-study --create-namespace --wait --timeout 3m
check 1 2 Install
helm upgrade hello-kubeadm "$chart" -n helm-study --set replicaCount=3 --wait --timeout 3m
check 2 3 Upgrade
helm rollback hello-kubeadm 1 -n helm-study --wait --timeout 3m
check 3 2 Rollback

# Compare the rendered Helm resources without runtime fields added by Kubernetes.
diff -u "$work/revision-1.yaml" "$work/revision-3.yaml"
echo "Rollback restored the original Helm manifest."
if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
  printf '\nRevision 3 matches the manifest from revision 1.\n' >> "$GITHUB_STEP_SUMMARY"
fi
