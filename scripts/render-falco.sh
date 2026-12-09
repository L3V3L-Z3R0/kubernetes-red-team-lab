#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export HELM_REPOSITORY_CONFIG="$work/repositories.yaml"
export HELM_REPOSITORY_CACHE="$work/cache"
chart=gitops/platform/falco
values=gitops/environments/team-lab/falco-values.yaml
helm repo add falcosecurity https://falcosecurity.github.io/charts
helm dependency build "$chart" --skip-refresh
helm lint --strict "$chart" -f "$values"
helm template platform-falco "$chart" -n falco -f "$values" > /dev/null
