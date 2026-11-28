"""Smoke tests for app.py — these should pass at every stage of the project."""

import app as app_module


def client():
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def test_home_page_loads():
    resp = client().get("/")
    assert resp.status_code == 200
    assert b"Renewable Electricity Growth Explorer" in resp.data


def test_charts_return_png():
    for kind in ("main", "ranking"):
        resp = client().get(f"/chart/{kind}.png")
        assert resp.status_code == 200
        assert resp.mimetype == "image/png"
        assert resp.data[:8] == b"\x89PNG\r\n\x1a\n"


def test_unknown_chart_is_404():
    assert client().get("/chart/nope.png").status_code == 404
