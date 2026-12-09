#!/usr/bin/env bash
set -euo pipefail

# Run on a host with kubectl access to the cluster and Python 3 installed.
node="${1:-app}"
since="${2:-10m}"

pod="$(kubectl get pods -n falco \
  --field-selector "spec.nodeName=$node,status.phase=Running" \
  -o jsonpath='{range .items[*]}{.metadata.name}{" "}{.spec.containers[*].name}{"\n"}{end}' |
  awk '{for(i=2;i<=NF;i++) if($i=="falco"){print $1; exit}}')"

if [[ -z "$pod" ]]; then
  echo "No running Falco Pod found on node: $node" >&2
  exit 1
fi

echo "Target: $node / $pod | Since: $since (last 100 lines, then follow)" >&2

kubectl logs -n falco "$pod" \
  -c falco --since="$since" --tail=100 -f |
python3 -u -c '
import re
import sys

reset = "\033[0m"
color_enabled = sys.stdout.isatty()

try:
    for line in sys.stdin:
        line = line.split(" k8smeta_pod_name=", 1)[0].rstrip()
        if color_enabled:
            for word, color in [
                ("Critical", "\033[31m"),
                ("Warning", "\033[33m"),
                ("Notice", "\033[36m"),
            ]:
                line = re.sub(
                    r"\b" + word + r"\b",
                    lambda m: color + m.group(0) + reset,
                    line,
                )
            line = re.sub(
                r"(Pod: |Proc: |Dest: |File: )(\S+)",
                lambda m: m.group(1) + "\033[36m" + m.group(2) + reset,
                line,
            )
        print(line)
except KeyboardInterrupt:
    pass
'
