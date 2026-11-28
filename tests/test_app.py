from pathlib import Path

from app import create_app


def test_dispatch_console_is_served():
    client = create_app().test_client()
    response = client.get("/dispatch")
    assert response.status_code == 200
    assert b"Dispatcher Console" in response.data
    assert b"incident-form" in response.data


def test_frontend_assets_are_referenced():
    template = Path("templates/dispatch.html").read_text(encoding="utf-8")
    assert "url_for('static', filename='css/dispatch.css')" in template
    assert "url_for('static', filename='js/dispatch.js')" in template
