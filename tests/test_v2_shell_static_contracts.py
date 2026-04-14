from pathlib import Path


def _read(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def test_main_registers_original_and_v2_shell_routes() -> None:
    main_py = _read("apps/api/app/main.py")

    for route in (
        '"/app"',
        '"/app/"',
        '"/app/index.html"',
        '"/product"',
        '"/product/"',
        '"/product/index.html"',
        '"/app-v2"',
        '"/app-v2/"',
        '"/app-v2/index.html"',
        '"/product-v2"',
        '"/product-v2/"',
        '"/product-v2/index.html"',
    ):
        assert route in main_py

    assert 'application.mount("/app", StaticFiles(directory=WEB_DIR, html=True), name="web")' in main_py
    assert 'application.mount("/product", StaticFiles(directory=PRODUCT_WEB_DIR, html=True), name="product-web")' in main_py
    assert 'application.mount("/app-v2", StaticFiles(directory=WEB_V2_DIR, html=True), name="web-v2")' in main_py
    assert 'application.mount("/product-v2", StaticFiles(directory=PRODUCT_WEB_V2_DIR, html=True), name="product-web-v2")' in main_py


def test_v2_shells_keep_real_fetch_flow_and_opt_in_demo_toggle() -> None:
    web_v1 = _read("apps/web/index.html")
    web_v2 = _read("apps/web_v2/index.html")
    product_v1 = _read("apps/product_web/index.html")
    product_v2 = _read("apps/product_web_v2/index.html")

    # Original shells remain free of v2-specific demo toggles.
    assert "ENABLE_DEMO_DATA" not in web_v1
    assert "ENABLE_DEMO_DATA" not in product_v1

    # V2 shells keep real fetch flow and add explicit opt-in demo mode.
    assert "const ENABLE_DEMO_DATA = false;" in web_v2
    assert "const ENABLE_DEMO_DATA = false;" in product_v2
    assert "fetch(buildApiUrl(path)" in web_v1
    assert "fetch(buildApiUrl(path)" in web_v2
    assert "fetch(buildApiUrl(path)" in product_v1
    assert "fetch(buildApiUrl(path)" in product_v2

    # Product contracts and operational contracts stay wired in their own surfaces.
    assert "/api/v1/product/tenders" in product_v1
    assert "/api/v1/product/tenders" in product_v2
    assert "/api/v1/tenders" in web_v1
    assert "/api/v1/tenders" in web_v2

