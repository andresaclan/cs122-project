"""Smoke tests for app.py — these should pass at every stage of the project."""

from html import escape

import app as app_module


def client():
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def test_home_page_loads():
    resp = client().get("/")
    assert resp.status_code == 200
    assert b"Renewable Electricity Growth Explorer" in resp.data
    assert b'action="/results"' in resp.data


def test_charts_return_png():
    for kind in ("main", "ranking"):
        resp = client().get(f"/chart/{kind}.png")
        assert resp.status_code == 200
        assert resp.mimetype == "image/png"
        assert resp.data[:8] == b"\x89PNG\r\n\x1a\n"


def test_unknown_chart_is_404():
    assert client().get("/chart/nope.png").status_code == 404


def test_results_preserve_selection_for_edit_and_download(clean_df, monkeypatch):
    monkeypatch.setattr(app_module, "_df_cache", clean_df)
    browser = client()
    query = "countries=A&sources=wind&start=2001&end=2002"
    results = browser.get(f"/results?{query}")
    assert results.status_code == 200
    assert f'href="/?{escape(query)}"'.encode() in results.data
    assert f'href="/download.csv?{escape(query)}"'.encode() in results.data

    home = browser.get(f"/?{query}")
    assert b'name="countries" value="A" checked' in home.data
    assert b'<option selected>2001</option>' in home.data

    download = browser.get(f"/download.csv?{query}")
    assert download.mimetype == "text/csv"
    assert download.get_data(as_text=True).splitlines() == [
        "country,code,year,source,twh",
        "A,AAA,2001,wind,10.0",
        "A,AAA,2002,wind,12.0",
    ]


def test_results_prompt_for_a_missing_selection(clean_df, monkeypatch):
    monkeypatch.setattr(app_module, "_df_cache", clean_df)
    results = client().get("/results?start=2001")
    assert results.status_code == 200
    assert b"Choose at least one country and one energy source." in results.data
