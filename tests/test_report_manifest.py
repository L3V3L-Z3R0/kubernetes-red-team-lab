"""Check the report service deployment contract without a running cluster."""

from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
NAME = "internal-report-service"
MANIFESTS = ROOT / "gitops/apps" / NAME
APP = ROOT / "apps" / NAME
ARGO = ROOT / "gitops/bootstrap" / f"{NAME}-application.yaml"


def read(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_service_selects_the_deployment_and_reaches_both_probes():
    deployment = read(MANIFESTS / "deployment.yaml")["spec"]
    service = read(MANIFESTS / "service.yaml")["spec"]
    template = deployment["template"]
    assert service["type"] == "ClusterIP"
    assert service["selector"] == deployment["selector"]["matchLabels"]
    assert service["selector"]["app"] == NAME
    assert service["selector"].items() <= template["metadata"]["labels"].items()

    (container,) = template["spec"]["containers"]
    (port,) = service["ports"]
    (listener,) = container["ports"]
    assert port["port"] == 80
    assert port["protocol"] == listener["protocol"] == "TCP"
    assert port["targetPort"] == listener["containerPort"] == 5000
    for probe in ("readinessProbe", "livenessProbe"):
        assert container[probe]["httpGet"] == {"path": "/health", "port": port["targetPort"]}


def test_pod_matches_the_local_image_user_and_exposed_port():
    pod = read(MANIFESTS / "deployment.yaml")["spec"]["template"]["spec"]
    (container,) = pod["containers"]
    assert container["image"] == f"{NAME}:local"
    assert container["imagePullPolicy"] == "IfNotPresent"
    assert pod["automountServiceAccountToken"] is False
    identity = pod["securityContext"]
    assert identity["runAsNonRoot"] is True
    assert identity["runAsUser"] > 0
    instructions = (APP / "Dockerfile").read_text().splitlines()
    assert f"USER {identity['runAsUser']}:{identity['runAsGroup']}" in instructions
    assert f"EXPOSE {container['ports'][0]['containerPort']}" in instructions


def test_argocd_targets_the_manifest_directory_and_namespace_with_manual_sync():
    app = read(ARGO)
    assert app["kind"] == "Application"
    assert app["metadata"]["name"] == NAME
    spec = app["spec"]
    assert spec["source"]["repoURL"] == "https://github.com/L3V3L-Z3R0/kubernetes-red-team-lab.git"
    assert spec["source"]["targetRevision"] == "main"
    assert spec["source"]["path"] == MANIFESTS.relative_to(ROOT).as_posix()
    namespace = read(MANIFESTS / "namespace.yaml")["metadata"]["name"]
    assert spec["destination"]["namespace"] == namespace
    for file in ("deployment.yaml", "service.yaml"):
        assert read(MANIFESTS / file)["metadata"]["namespace"] == namespace
    assert "automated" not in spec.get("syncPolicy", {})
