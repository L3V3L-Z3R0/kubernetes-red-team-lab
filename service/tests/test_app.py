import json

import pytest

from service.app import REPORTS, create_app


@pytest.fixture
def client():
    return create_app().test_client()


def test_catalog_has_stable_order_and_matching_detail(client):
    response = client.get("/reports")
    assert response.status_code == 200
    body = response.get_json()
    assert body["total"] == len(body["items"]) == 3
    assert [item["id"] for item in body["items"]] == [
        "helm-rollout",
        "probe-check",
        "rollback-check",
    ]
    for item in body["items"]:
        assert client.get(f"/reports/{item['id']}").get_json() == item


def test_catalog_order_is_independent_of_input(client):
    reversed_client = create_app(reversed(REPORTS)).test_client()
    assert reversed_client.get("/reports").data == client.get("/reports").data


def test_duplicate_ids_fail_at_startup():
    with pytest.raises(ValueError, match="unique"):
        create_app([REPORTS[0], REPORTS[0]])


@pytest.mark.parametrize("path", ["/reports", "/reports/helm-rollout"])
def test_unchanged_resource_returns_no_body(client, path):
    etag = client.get(path).headers["ETag"]
    cached = client.get(path, headers={"If-None-Match": etag})
    assert cached.status_code == 304
    assert cached.data == b""
    assert cached.headers["ETag"] == etag
    assert client.get(path, headers={"If-None-Match": '"old"'}).status_code == 200


def test_unknown_report_and_route_are_json(client):
    for path in ("/reports/missing", "/missing"):
        response = client.get(path)
        assert response.status_code == 404
        assert response.get_json()["error"]


def test_write_is_rejected_without_losing_allow_header(client):
    response = client.post("/reports")
    assert response.status_code == 405
    assert response.is_json
    assert "GET" in response.headers["Allow"]


def test_healthy_probes_are_quiet(client, capsys):
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 200
    assert capsys.readouterr().out == ""


def test_empty_catalog_fails_readiness_only(capsys):
    client = create_app([]).test_client()
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 503
    assert json.loads(capsys.readouterr().out)["status"] == 503


def test_logs_use_only_route_template_and_response_metadata(client, capsys):
    client.get(
        "/reports/example-id?note=example-query",
        headers={"X-Example": "example-header"},
    )
    event = json.loads(capsys.readouterr().out)
    assert set(event) == {"method", "route", "status", "duration_ms"}
    assert event["route"] == "/reports/<report_id>"
    assert event["method"] == "GET"
    assert event["status"] == 404
    assert event["duration_ms"] >= 0
    assert "example-" not in str(event)
