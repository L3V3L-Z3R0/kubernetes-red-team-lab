#!/usr/bin/env bash
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

helm template report-api "$here/../charts/report-api" \
  --namespace reports \
  --show-only templates/deployment.yaml > "$work/deployment.yaml"

if ! kyverno apply "$here/require-explicit-automount.yaml" \
  --resource "$work/deployment.yaml" \
  --values-file "$here/tests/namespaces.yaml" \
  --policy-report --output-format json > "$work/report.json"; then
  echo "Kyverno rejected the rendered Deployment or could not evaluate it." >&2
  exit 1
fi

# A successful CLI exit can also mean no resource matched the selector.
python3 - "$work/report.json" <<'PY'
import json
import sys

try:
    with open(sys.argv[1], encoding="utf-8") as stream:
        rows = json.load(stream).get("results") or []
except json.JSONDecodeError:
    raise SystemExit("Kyverno produced no JSON report. Check the namespace selector.")

target = {"apiVersion": "apps/v1", "kind": "Deployment", "namespace": "reports", "name": "report-api"}
if len(rows) != 1 or rows[0].get("resources") != [target]:
    raise SystemExit("Expected exactly one evaluation of reports/report-api.")
row = rows[0]
if row.get("policy") != "require-explicit-automount" or row.get("result") != "pass":
    raise SystemExit(f"Policy check failed: {row.get('message', 'no message')}")
print("PASS  require-explicit-automount  Deployment reports/report-api")
PY
