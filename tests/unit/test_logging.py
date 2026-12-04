import json
import logging

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.middleware import register_request_logging
from app.logging_config import JsonFormatter, request_id_var


def make_client() -> TestClient:
    app = FastAPI()
    register_request_logging(app)

    @app.get("/ping")
    def ping() -> dict:
        return {"ok": True}

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    return TestClient(app)


def test_response_has_request_id_and_summary_line(caplog):
    with caplog.at_level(logging.INFO, logger="app.request"):
        response = make_client().get("/ping")
    assert len(response.headers["X-Request-ID"]) == 12
    assert "method=GET path=/ping status=200" in caplog.text


def test_health_is_not_logged_at_info(caplog):
    with caplog.at_level(logging.INFO, logger="app.request"):
        make_client().get("/health")
    request_lines = [r.getMessage() for r in caplog.records if r.name == "app.request"]
    assert not any("/health" in line for line in request_lines)


def test_json_formatter_outputs_valid_json_with_request_id():
    token = request_id_var.set("abc123")
    try:
        record = logging.LogRecord("x", logging.INFO, "f", 1, "مرحبا %s", ("بك",), None)
        record.request_id = request_id_var.get()
        data = json.loads(JsonFormatter().format(record))
    finally:
        request_id_var.reset(token)
    assert data["request_id"] == "abc123" and data["message"] == "مرحبا بك"
