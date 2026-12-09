"""Serve a fixed set of synthetic reports without a database or writable volume."""

import json
from time import monotonic_ns

from flask import Flask, g, jsonify, request
from werkzeug.exceptions import HTTPException

LOGGED_METHODS = {"GET", "HEAD", "OPTIONS", "POST", "PUT", "PATCH", "DELETE"}

# These records describe fictional runs. Keep identifiers stable across restarts.
REPORTS = (
    {
        "id": "helm-rollout",
        "title": "Replica count after a chart update",
        "summary": "The sample deployment reached its requested replica count.",
    },
    {
        "id": "probe-check",
        "title": "Readiness during startup",
        "summary": "The service accepted traffic after the catalog became available.",
    },
    {
        "id": "rollback-check",
        "title": "Catalog response after rollback",
        "summary": "The sample response matched the previous revision.",
    },
)


def create_app(reports=REPORTS):
    app = Flask(__name__, static_folder=None)
    catalog = {}
    for report in reports:
        key = report["id"]
        if key in catalog:
            raise ValueError("Report IDs must be unique")
        catalog[key] = dict(report)

    @app.before_request
    def start_timer():
        g.started_ns = monotonic_ns()

    @app.after_request
    def log_response(response):
        if request.endpoint in {"health", "ready"} and response.status_code == 200:
            return response

        # Route templates have bounded cardinality and omit user-supplied IDs.
        event = {
            "method": request.method if request.method in LOGGED_METHODS else "OTHER",
            "route": request.url_rule.rule if request.url_rule else "unmatched",
            "status": response.status_code,
            "duration_ms": round((monotonic_ns() - g.started_ns) / 1_000_000, 3),
        }
        print(json.dumps(event), flush=True)
        return response

    @app.errorhandler(HTTPException)
    def http_error(error):
        # Preserve protocol headers such as Allow on a 405 response.
        response = error.get_response()
        response.data = app.json.dumps({"error": error.name})
        response.content_type = "application/json"
        return response

    @app.get("/healthz")
    def health():
        return {"status": "ok"}

    @app.get("/readyz")
    def ready():
        if not catalog:
            return {"status": "empty"}, 503
        return {"status": "ready"}

    @app.get("/reports")
    def list_reports():
        items = [catalog[key] for key in sorted(catalog)]
        return conditional_json({"items": items, "total": len(items)})

    @app.get("/reports/<report_id>")
    def get_report(report_id):
        if report_id not in catalog:
            return {"error": "Report not found"}, 404
        return conditional_json(catalog[report_id])

    return app


def conditional_json(data):
    response = jsonify(data)
    response.add_etag()
    return response.make_conditional(request)


app = create_app()
