"""Keep the Argo CD project boundary in sync with the rendered chart."""

import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_project_covers_only_the_resources_rendered_by_the_application():
    project, app = yaml.safe_load_all((ROOT / "gitops/report-api.yaml").read_text())
    assert project["kind"] == "AppProject"
    assert app["kind"] == "Application"
    assert project["metadata"]["namespace"] == app["metadata"]["namespace"] == "argocd"
    spec, control = app["spec"], project["spec"]
    source, destination = spec["source"], spec["destination"]
    assert spec["project"] == project["metadata"]["name"]
    assert control["sourceRepos"] == [source["repoURL"]]
    assert control["destinations"] == [destination]
    assert destination == {"namespace": "catalog", "server": "https://kubernetes.default.svc"}
    assert not control.get("clusterResourceWhitelist")
    assert not spec.get("syncPolicy", {}).get("automated")
    assert source["path"] == "charts/report-api"
    rendered = subprocess.check_output(
        ["helm", "template", source["helm"]["releaseName"], str(ROOT / source["path"]),
         "--namespace", destination["namespace"]], text=True
    )
    objects = [obj for obj in yaml.safe_load_all(rendered) if obj]
    assert all(o["metadata"]["namespace"] == destination["namespace"] for o in objects)
    kinds = {(o["apiVersion"].rpartition("/")[0], o["kind"]) for o in objects}
    assert kinds == {("apps", "Deployment"), ("", "Service"), ("", "ServiceAccount")}
    assert kinds == {(r["group"], r["kind"]) for r in control["namespaceResourceWhitelist"]}
