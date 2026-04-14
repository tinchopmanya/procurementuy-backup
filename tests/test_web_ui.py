import re

import pytest

pytest.importorskip("httpx")

from fastapi.testclient import TestClient

from app.main import create_app


def build_client() -> TestClient:
    return TestClient(create_app())


def test_web_ui_is_served_from_api() -> None:
    client = build_client()

    response = client.get("/app/")

    assert response.status_code == 200
    assert "Procurement Intelligence UY" in response.text
    assert "Inbox de oportunidades" in response.text
    assert "Ordenar por cierre" in response.text
    assert "Volver al inbox" in response.text
    assert "Ops" in response.text
    assert "Discovery" in response.text
    assert "Suppliers" in response.text
    assert "Explainable Ops Dashboard" in response.text
    assert "Lineage simple" in response.text
    assert 'window.__APP_VERSION__ = "2026-04-14-baseline-consolidate-1";' in response.text
    assert "const API_MAX_PAGE_SIZE = 100;" in response.text
    assert "limit=200" not in response.text
    assert response.headers["cache-control"] == "no-store, no-cache, must-revalidate"
    assert response.headers["pragma"] == "no-cache"
    assert response.headers["expires"] == "0"
    assert "etag" not in response.headers
    assert "last-modified" not in response.headers


def test_web_ui_v2_is_served_from_api_without_changing_original_shell() -> None:
    client = build_client()

    response = client.get("/app-v2/")

    assert response.status_code == 200
    assert "Dashboard v2" in response.text
    assert "API status v2: pendiente" in response.text
    assert "ENABLE_DEMO_DATA = false" in response.text
    assert "/api/v1/tenders" in response.text
    assert response.headers["cache-control"] == "no-store, no-cache, must-revalidate"
    assert response.headers["pragma"] == "no-cache"
    assert response.headers["expires"] == "0"


def test_web_ui_bootstrap_requests_keep_limits_within_backend_bounds() -> None:
    client = build_client()

    response = client.get("/app/")

    assert response.status_code == 200
    html = response.text

    api_max_match = re.search(r"const API_MAX_PAGE_SIZE = (\d+);", html)
    assert api_max_match is not None
    api_max_page_size = int(api_max_match.group(1))
    assert api_max_page_size == 100

    bootstrap_requests = re.findall(r"safeApiFetch\((`|\")([^`\"]+)(`|\")\)", html)
    assert bootstrap_requests

    checked_paths = []
    for _quote_left, path, _quote_right in bootstrap_requests:
        if not any(
            token in path
            for token in (
                "/api/v1/tenders?limit=",
                "/api/v1/alerts?limit=",
                "/api/v1/tasks?limit=",
                "/api/v1/admin/downloads/recent?limit=",
            )
        ):
            continue
        checked_paths.append(path)
        assert "limit=200" not in path
        if "${BOOTSTRAP_PAGE_SIZE}" in path or "${OPS_RECENT_DOWNLOADS_PAGE_SIZE}" in path:
            continue
        limit_match = re.search(r"limit=(\d+)", path)
        assert limit_match is not None
        assert int(limit_match.group(1)) <= api_max_page_size

    assert "/api/v1/tenders?limit=${BOOTSTRAP_PAGE_SIZE}&order=published_desc" in checked_paths
    assert "/api/v1/alerts?limit=${BOOTSTRAP_PAGE_SIZE}&order=triggered_desc" in checked_paths
    assert "/api/v1/tasks?limit=${BOOTSTRAP_PAGE_SIZE}&order=updated_desc" in checked_paths
    assert "/api/v1/admin/downloads/recent?limit=${OPS_RECENT_DOWNLOADS_PAGE_SIZE}" in checked_paths


def test_web_ui_ops_view_keeps_partial_state_when_one_request_fails() -> None:
    client = build_client()

    response = client.get("/app/")

    assert response.status_code == 200
    html = response.text
    assert 'state.opsDownloadsBySource = bySource.ok ? bySource.data : { items: [] };' in html
    assert 'state.opsDownloadsByType = byType.ok ? byType.data : { items: [] };' in html
    assert 'state.opsIssues = issues.ok ? issues.data : null;' in html
    assert 'renderApiWarnings(["ops-summary", "ops-funnel", "ops-downloads", "ops-source", "ops-type", "ops-issues"])' in html
    assert 'const issues = state.opsIssues || {' in html
    assert 'safeApiFetch("/api/v1/discovery/catalog")' in html
    assert 'safeApiFetch("/api/v1/downloads/queue")' in html
    assert 'safeApiFetch("/api/v1/downloads/rejected")' in html
    assert 'safeApiFetch("/api/v1/downloads/runs?limit=25")' in html
    assert 'safeApiFetch("/api/v1/ingestion/sources")' in html


def test_web_ui_discovery_copy_uses_code_tags_instead_of_raw_backticks() -> None:
    client = build_client()

    response = client.get("/app/")

    assert response.status_code == 200
    html = response.text
    assert "<code>download_decision</code>" in html
    assert "<code>download_run</code>" in html
    assert "<code>SourceSystem</code>" in html
    assert "<code>IngestionRun</code>" in html
    assert "<code>result_status</code>" in html
    assert "`download_decision`" not in html
    assert "`download_run`" not in html
    assert "`SourceSystem`" not in html
    assert "`IngestionRun`" not in html
    assert "`result_status`" not in html


def test_web_ui_shell_ignores_conditional_cache_headers() -> None:
    client = build_client()

    first = client.get("/app/")
    second = client.get(
        "/app/",
        headers={
            "if-none-match": '"stale-shell"',
            "if-modified-since": "Sat, 11 Apr 2026 00:00:00 GMT",
        },
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.text == first.text


def test_web_ui_version_health_endpoint_exposes_active_ui_version() -> None:
    client = build_client()

    response = client.get("/api/v1/health/ui-version")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "ui",
        "version": "2026-04-14-baseline-consolidate-1",
    }


def test_graph_ui_v1_is_served_from_api() -> None:
    client = build_client()

    response = client.get("/graph-v1/")

    assert response.status_code == 200
    assert "Procurement Graph v1" in response.text
    assert "vis-network" in response.text
    assert "ENABLE_DEMO_DATA = false" in response.text
    assert '/api/v1/graph/procurement' in response.text
