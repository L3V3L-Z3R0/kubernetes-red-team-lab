#!/usr/bin/env bash
# Install only the tools needed by the current x86_64 Linux CI job.
set -euo pipefail
: "${RUNNER_TEMP:?}" "${GITHUB_PATH:?}"
bin="$RUNNER_TEMP/catalog-tools"
mkdir -p "$bin"
echo "$bin" >> "$GITHUB_PATH"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
download() {
  curl -fsSL --retry 3 "$1" -o asset
  printf '%s  asset\n' "$2" | sha256sum --check -
}
for tool in "$@"; do
  case "$tool" in
    helm)
      download https://get.helm.sh/helm-v4.3.3-linux-amd64.tar.gz \
        6cdf79e68da335e67f615c89c9ff090ff4733dbfef5ee8fd5f93ffbdd7460656
      tar xzf asset linux-amd64/helm
      install linux-amd64/helm "$bin/helm" ;;
    kind)
      download https://github.com/kubernetes-sigs/kind/releases/download/v0.33.0/kind-linux-amd64 \
        aee6151561422756b764a4ae28e7f44cda5af5a9eead3cc9985112b1de8d8e0d
      install asset "$bin/kind" ;;
    kyverno)
      download https://github.com/kyverno/kyverno/releases/download/v1.20.0/kyverno-cli_v1.20.0_linux_x86_64.tar.gz \
        06b8f3ca7b5626473be8fb4d343ad54ab84e317142766f72420e7d44b80942e2
      tar xzf asset kyverno
      install kyverno "$bin/kyverno" ;;
    terraform)
      download https://releases.hashicorp.com/terraform/1.17.3/terraform_1.17.3_linux_amd64.zip \
        c020da3e2b9e6ab1484119034bfe4233aa2b1669fc10e2455edded020ccd0510
      unzip -q asset terraform
      install terraform "$bin/terraform" ;;
    *) echo "Unknown tool: $tool" >&2; exit 2 ;;
  esac
done
