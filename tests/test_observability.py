"""Offline checks for the published audit policy and Falco configuration."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CHART = ROOT / "gitops/platform/falco"


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_audit_policy_limits_recorded_data():
    policy = load(ROOT / "cluster-bootstrap/kubeadm/audit/k8s_audit_policy_report_redteam.yaml")
    assert (policy["apiVersion"], policy["kind"]) == ("audit.k8s.io/v1", "Policy")
    rules = policy["rules"]
    assert rules[-1] == {"level": "None"}
    assert all(rule["level"] == "Metadata" for rule in rules[:-1])
    assert policy["omitManagedFields"] is True
    assert "RequestReceived" in policy["omitStages"]
    # Account names and namespaces in the public copy must stay aligned.
    readers = {
        user
        for rule in rules
        if any("secrets" in item["resources"] for item in rule.get("resources", []))
        for user in rule["users"]
    }
    assert readers == {
        "system:serviceaccount:reports:report-api",
        "system:serviceaccount:operations:ops-reader",
    }


def test_falco_rule_copy_and_output_fields():
    rules_file = CHART / "rules/falco_report_redteam_rules.yaml"
    configured = load(CHART / "values.yaml")["falco"]["customRules"]
    assert set(configured) == {rules_file.name}
    assert configured[rules_file.name] == rules_file.read_text(encoding="utf-8").rstrip()
    rules = [entry for entry in load(rules_file) if "rule" in entry]
    assert rules and len({r["rule"] for r in rules}) == len(rules)
    for rule in rules:
        assert rule["condition"].strip()
        assert rule["priority"] in {"NOTICE", "WARNING", "CRITICAL"}
        assert rule["output"].strip()
        assert "%proc.cmdline" not in rule["output"]
        assert "%user.name" not in rule["output"]


def test_falco_dependency_and_public_profile():
    chart = load(CHART / "Chart.yaml")
    locked = load(CHART / "Chart.lock")
    assert chart["dependencies"] == locked["dependencies"]
    defaults = load(CHART / "values.yaml")["falco"]
    assert defaults["driver"]["kind"] == "modern_ebpf"
    assert defaults["driver"]["modernEbpf"]["leastPrivileged"] is True
    assert not defaults.get("containerSecurityContext", {}).get("privileged", False)
    override = load(ROOT / "gitops/environments/team-lab/falco-values.yaml")["falco"]
    for config in (defaults, override):
        assert config["falcosidekick"]["enabled"] is False
        assert config["falcosidekick"]["webui"]["enabled"] is False


def test_falco_application_uses_local_chart_and_manual_sync():
    app = load(ROOT / "gitops/bootstrap/argocd/falco-application.yaml")["spec"]
    assert not app["syncPolicy"].get("automated")
    assert app["destination"]["namespace"] == "falco"
    source = app["source"]
    assert source["repoURL"] == "https://github.com/L3V3L-Z3R0/kubernetes-security-engineering.git"
    assert source["targetRevision"] == "main"
    assert ROOT / source["path"] == CHART
    assert [(CHART / f).resolve() for f in source["helm"]["valueFiles"]] == [
        CHART / "values.yaml",
        ROOT / "gitops/environments/team-lab/falco-values.yaml",
    ]
