import json
from pathlib import Path

from fastapi.testclient import TestClient

from lab.app import create_app
from sovereign.log_safety import log_value

STATIC_DIR = Path(__file__).resolve().parents[1] / "lab" / "static"


def test_log_value_normal_identifier():
    assert json.loads(log_value("node-123")) == "node-123"


def test_log_value_quotes_and_backslashes():
    assert json.loads(log_value('say "hi" \\done')) == 'say "hi" \\done'


def test_log_value_multilingual_text():
    text = "café résumé naïve 日本語"
    assert json.loads(log_value(text)) == text


def test_log_value_empty_string():
    assert json.loads(log_value("")) == ""


def test_log_value_exception_message():
    exc = ValueError("boom")
    assert json.loads(log_value(exc)) == "boom"


def test_log_value_integer():
    assert json.loads(log_value(42)) == "42"


def test_log_value_output_is_ascii_one_line():
    result = log_value("café \n tab")
    assert all(ord(ch) < 128 for ch in result)
    assert "\n" not in result
    assert "\r" not in result


def test_log_value_integrates_with_logging(caplog):
    import logging

    logger = logging.getLogger("sovereign.tests.log_safety")
    with caplog.at_level(logging.WARNING, logger="sovereign.tests.log_safety"):
        logger.warning("node %s error %s", log_value("node-1"), log_value(ValueError("x")))
    assert len(caplog.records) == 1
    assert caplog.records[0].getMessage() == 'node "node-1" error "x"'


def test_static_assets_serve_exact_bytes():
    expected = {
        "/app.js": ("app.js", "application/javascript"),
        "/styles.css": ("styles.css", "text/css"),
        "/responsive.css": ("responsive.css", "text/css"),
    }
    with TestClient(create_app()) as client:
        for url, (name, media_type) in expected.items():
            asset_path = STATIC_DIR / name
            response = client.get(url)
            assert response.status_code == 200
            assert response.headers["content-type"].split(";", 1)[0] == media_type
            assert response.content == asset_path.read_bytes()


def test_unknown_static_asset_returns_404_not_found():
    with TestClient(create_app()) as client:
        response = client.get("/missing.txt")
        assert response.status_code == 404
        assert response.json() == {"detail": "NOT_FOUND"}
