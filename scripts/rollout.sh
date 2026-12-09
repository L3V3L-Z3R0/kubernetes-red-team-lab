#!/usr/bin/env bash
# Use a disposable kind cluster and an isolated kubeconfig, including on developer machines.
set -euo pipefail
cd "$(dirname "$0")/.."
for tool in docker kind kubectl helm python3 curl; do
  command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 1; }
done
work=$(mktemp -d)
export KUBECONFIG="$work/config"
cluster="catalog-$(basename "$work" | tr '[:upper:]' '[:lower:]' | tr -cd 'a-z0-9')"
creation_started=false
forward_pid=""
cleanup() {
  if [[ -n "$forward_pid" ]]; then kill "$forward_pid" 2>/dev/null || true; fi
  if "$creation_started"; then
    if [[ ${1:-0} != 0 && -s "$KUBECONFIG" ]]; then
      kubectl -n catalog get pods,deployments,services || true
    fi
    kind delete cluster --name "$cluster" || echo "Could not remove $cluster" >&2
  fi
  rm -rf "$work"
}
trap 'cleanup $?' EXIT
image=report-api:0.1.0
docker build -t "$image" service
creation_started=true
kind create cluster --name "$cluster" --kubeconfig "$KUBECONFIG" --wait 120s \
  --image kindest/node:v1.35.8@sha256:07b2536e30b803ed61d1677a79df6115f798ce64c80f9e22f6ed45afd09323c0
kind load docker-image "$image" --name "$cluster"
kubectl create namespace catalog
check() {
  local revision=$1 replicas=$2
  kubectl -n catalog rollout status deployment/report-api --timeout=120s
  kubectl -n catalog wait --for="jsonpath={.status.readyReplicas}=$replicas" deployment/report-api --timeout=120s
  helm history report-api -n catalog -o json | python3 -c '
import json, sys
last = json.load(sys.stdin)[-1]
if int(last["revision"]) != int(sys.argv[1]) or last["status"] != "deployed":
    raise SystemExit(f"Unexpected release state: {last}")
' "$revision"
  # Bind only to loopback and let the OS choose an unused port.
  kubectl -n catalog port-forward --address 127.0.0.1 service/report-api :80 >"$work/forward" 2>&1 &
  forward_pid=$!
  local port=""
  for _ in {1..30}; do
    port=$(sed -n 's/^Forwarding from 127[.]0[.]0[.]1:\([0-9]*\) .*/\1/p' "$work/forward")
    [[ -n "$port" ]] && break
    sleep 1
  done
  if [[ -z "$port" ]]; then cat "$work/forward" >&2; return 1; fi
  curl --fail --silent --show-error --max-time 10 --retry 3 \
    "http://127.0.0.1:$port/reports" >"$work/reports.json"
  kill "$forward_pid"
  wait "$forward_pid" || true
  forward_pid=""
  python3 - "$work/reports.json" "$work/baseline.json" "$revision" <<'PY'
import json, sys
from pathlib import Path

response, baseline = map(Path, sys.argv[1:3])
data = json.loads(response.read_text())
if data["total"] != 3 or len(data["items"]) != 3:
    raise SystemExit("Expected three example reports")
if {item["id"] for item in data["items"]} != {"helm-rollout", "probe-check", "rollback-check"}:
    raise SystemExit("Unexpected report IDs")
if sys.argv[3] == "1":
    baseline.write_text(json.dumps(data))
elif data != json.loads(baseline.read_text()):
    raise SystemExit("Catalog response changed after the initial installation")
PY
  if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
    printf '| %s | %s | %s | OK |\n' "$3" "$revision" "$replicas" >> "$GITHUB_STEP_SUMMARY"
  fi
  printf 'revision=%s ready=%s GET /reports OK\n' "$revision" "$replicas"
}
if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
  printf '### Helm release checks\n\n| Operation | Revision | Ready replicas | GET /reports |\n| --- | --- | --- | --- |\n' >> "$GITHUB_STEP_SUMMARY"
fi
helm install report-api charts/report-api -n catalog --wait --timeout 3m
check 1 2 Install
helm upgrade report-api charts/report-api -n catalog --set replicaCount=3 --wait --timeout 3m
check 2 3 Upgrade
helm rollback report-api 1 -n catalog --wait --timeout 3m
check 3 2 Rollback
