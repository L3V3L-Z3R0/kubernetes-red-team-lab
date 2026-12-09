"""Check the manifests Helm actually emits. No cluster or kubeconfig is needed."""

from pathlib import Path
import subprocess

import pytest
import yaml


CHART = Path(__file__).resolve().parents[1] / "charts" / "report-api"


def helm(*args, release="catalog"):
    return subprocess.run(
        ["helm", "template", release, str(CHART), "--namespace", "demo", *args],
        text=True,
        capture_output=True,
        check=False,
    )


def render(*args, release="catalog"):
    result = helm(*args, release=release)
    assert result.returncode == 0, result.stderr
    docs = list(yaml.safe_load_all(result.stdout))
    assert sorted(d["kind"] for d in docs) == ["Deployment", "Service", "ServiceAccount"]
    return {d["kind"]: d for d in docs}


def test_workload_identity_has_no_mounted_api_token():
    docs = render()
    for obj in docs.values():
        assert obj["metadata"]["namespace"] == "demo"
        assert obj["metadata"]["name"] == "catalog"
    account = docs["ServiceAccount"]
    pod = docs["Deployment"]["spec"]["template"]["spec"]
    assert pod["serviceAccountName"] == account["metadata"]["name"]
    assert account["automountServiceAccountToken"] is False
    assert pod["automountServiceAccountToken"] is False


def test_runtime_identity_and_writable_paths():
    pod = render()["Deployment"]["spec"]["template"]["spec"]
    identity = pod["securityContext"]
    assert identity["runAsNonRoot"] is True
    assert identity["runAsUser"] == identity["runAsGroup"] == identity["fsGroup"] == 10001
    assert identity["seccompProfile"]["type"] == "RuntimeDefault"

    (container,) = pod["containers"]
    security = container["securityContext"]
    assert security["allowPrivilegeEscalation"] is False
    assert security["readOnlyRootFilesystem"] is True
    assert security["capabilities"] == {"drop": ["ALL"]}
    assert not security.get("privileged", False)
    assert container["volumeMounts"] == [{"name": "tmp", "mountPath": "/tmp"}]
    assert pod["volumes"] == [{"name": "tmp", "emptyDir": {"sizeLimit": "32Mi"}}]


def test_service_selects_this_release_and_routes_to_the_probe_port():
    docs = render()
    service = docs["Service"]["spec"]
    deployment = docs["Deployment"]["spec"]
    labels = deployment["template"]["metadata"]["labels"]
    selector = service["selector"]
    assert selector == deployment["selector"]["matchLabels"]
    assert selector.items() <= labels.items()
    other = render(release="other")["Deployment"]["spec"]["template"]["metadata"]["labels"]
    assert not selector.items() <= other.items()

    assert service["type"] == "ClusterIP"
    (port,) = service["ports"]
    assert port["port"] == 80
    (container,) = deployment["template"]["spec"]["containers"]
    assert container["ports"] == [{"name": port["targetPort"], "containerPort": 8080}]
    for probe, path in [("livenessProbe", "/healthz"), ("readinessProbe", "/readyz")]:
        assert container[probe]["httpGet"] == {"port": port["targetPort"], "path": path}


def test_default_image_and_resource_budget():
    deployment = render()["Deployment"]["spec"]
    assert deployment["replicas"] == 2
    (container,) = deployment["template"]["spec"]["containers"]
    assert container["image"] == "report-api:0.1.0"
    assert container["imagePullPolicy"] == "IfNotPresent"
    assert container["resources"] == {
        "requests": {"cpu": "50m", "memory": "64Mi"},
        "limits": {"cpu": "250m", "memory": "256Mi"},
    }


def test_overrides_keep_selectors_stable_and_prefer_digest():
    digest = "sha256:" + "a" * 64
    docs = render(
        "--set", "replicaCount=3,service.port=8081,resources.limits.memory=384Mi",
        "--set", "image.repository=registry.example.com/team/catalog",
        "--set", f"image.digest={digest},image.tag=next,image.pullPolicy=Always",
    )
    deployment = docs["Deployment"]["spec"]
    assert deployment["selector"] == render()["Deployment"]["spec"]["selector"]
    assert deployment["replicas"] == 3
    assert docs["Service"]["spec"]["ports"][0]["port"] == 8081
    (container,) = deployment["template"]["spec"]["containers"]
    assert container["image"] == f"registry.example.com/team/catalog@{digest}"
    assert container["imagePullPolicy"] == "Always"
    assert container["resources"]["limits"]["memory"] == "384Mi"


@pytest.mark.parametrize(
    ("setting", "field"),
    [
        ("replicaCount=0", "replicaCount"),
        ("service.port=65536", "port"),
        ("image.digest=sha256:short", "digest"),
        ("image.pullPolicy=Sometimes", "pullPolicy"),
        ("image.repository=", "repository"),
        ("replicas=3", "replicas"),
    ],
)
def test_schema_rejects_invalid_values(setting, field):
    result = helm("--set", setting)
    assert result.returncode != 0
    assert field in result.stderr
