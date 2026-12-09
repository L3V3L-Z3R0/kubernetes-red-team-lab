"""Render the original hello-kubeadm chart without contacting a cluster."""

from pathlib import Path
import subprocess

import yaml


ROOT = Path(__file__).resolve().parents[1]
CHART = ROOT / "gitops/apps/hello-kubeadm"
TEAM = ROOT / "gitops/environments/team-lab/hello-kubeadm-values.yaml"


def render(*args, release="hello-kubeadm"):
    output = subprocess.check_output(
        ["helm", "template", release, str(CHART), "--namespace", "helm-study", *args],
        text=True,
    )
    resources = list(yaml.safe_load_all(output))
    by_kind = {obj["kind"]: obj for obj in resources}
    assert len(by_kind) == len(resources), "Unexpected duplicate resource kind"
    return by_kind


def test_default_service_and_probes_reach_the_http_listener():
    resources = render()
    assert set(resources) == {"Deployment", "Service", "ServiceAccount"}
    assert all(obj["metadata"]["name"] == "hello-kubeadm" for obj in resources.values())
    deployment = resources["Deployment"]["spec"]
    service = resources["Service"]["spec"]
    assert service["type"] == "ClusterIP"
    assert service["selector"] == deployment["selector"]["matchLabels"]
    assert service["selector"].items() <= deployment["template"]["metadata"]["labels"].items()

    (container,) = deployment["template"]["spec"]["containers"]
    assert container["image"] == "registry.k8s.io/e2e-test-images/agnhost:2.53"
    (listener,) = container["ports"]
    (port,) = service["ports"]
    assert "nodePort" not in port
    assert port["port"] == listener["containerPort"] == 8080
    assert f"--http-port={listener['containerPort']}" in container["args"]
    assert port["targetPort"] == listener["name"] == "http"
    for probe in ("readinessProbe", "livenessProbe"):
        assert container[probe]["tcpSocket"]["port"] == listener["name"]


def test_default_identity_and_resource_budget():
    resources = render()
    pod = resources["Deployment"]["spec"]["template"]["spec"]
    account = resources["ServiceAccount"]
    assert pod["serviceAccountName"] == account["metadata"]["name"]
    assert pod["automountServiceAccountToken"] is False
    assert account["automountServiceAccountToken"] is False
    assert pod["securityContext"]["seccompProfile"]["type"] == "RuntimeDefault"
    (container,) = pod["containers"]
    assert container["securityContext"]["allowPrivilegeEscalation"] is False
    assert container["securityContext"]["capabilities"]["drop"] == ["ALL"]
    assert container["resources"]["requests"] == {"cpu": "25m", "memory": "32Mi"}
    assert container["resources"]["limits"] == {"cpu": "100m", "memory": "64Mi"}


def test_team_overlay_changes_only_service_exposure():
    baseline = render()
    team = render("-f", str(TEAM))
    service = team["Service"]["spec"]
    assert service.pop("type") == "NodePort"
    assert service["ports"][0].pop("nodePort") == 30080
    service["type"] = "ClusterIP"
    assert team == baseline


def test_scaling_preserves_the_pod_template_and_selectors():
    initial = render()["Deployment"]["spec"]
    scaled = render("--set", "replicaCount=3")["Deployment"]["spec"]
    assert initial.pop("replicas") == 2
    assert scaled.pop("replicas") == 3
    assert initial == scaled


def test_releases_select_different_pods():
    first = render()
    other = render(release="another")
    selector = first["Service"]["spec"]["selector"]
    labels = other["Deployment"]["spec"]["template"]["metadata"]["labels"]
    assert not selector.items() <= labels.items()


def test_existing_service_account_is_reused_without_creating_one():
    resources = render("--set", "serviceAccount.create=false,serviceAccount.name=existing")
    assert "ServiceAccount" not in resources
    pod = resources["Deployment"]["spec"]["template"]["spec"]
    assert pod["serviceAccountName"] == "existing"
    assert pod["automountServiceAccountToken"] is False
