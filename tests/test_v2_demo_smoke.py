import os
import socket
import subprocess
import sys
import time
from contextlib import closing

import pytest

playwright = pytest.importorskip("playwright.sync_api")

if sys.version_info < (3, 12):
    pytest.skip("Smoke browser tests require Python 3.12+ runtime.", allow_module_level=True)


def _get_free_port() -> int:
    with closing(socket.socket(socket.AF_INET, socket.SOCK_STREAM)) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.fixture(scope="module")
def live_server() -> str:
    port = _get_free_port()
    env = os.environ.copy()
    env["PYTHONPATH"] = "apps/api:apps/worker:libs/contracts/src:libs/db/src:libs/utils/src"
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(60):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                if sock.connect_ex(("127.0.0.1", port)) == 0:
                    break
            time.sleep(0.2)
        else:
            pytest.fail("Could not start uvicorn for smoke tests.")
        yield f"http://127.0.0.1:{port}"
    finally:
        process.terminate()
        process.wait(timeout=10)


@pytest.mark.parametrize(
    ("path", "expected_text"),
    [
        ("/app-v2/?demo=complete", "Inbox de oportunidades"),
        ("/app-v2/?demo=empty", "No hay tenders para los filtros activos"),
        ("/app-v2/?demo=error", "No se pudo cargar la UI"),
        ("/app-v2/?demo=no-documents#/tender/demo-tender-001", "Sin documentos asociados"),
        ("/app-v2/?demo=no-evidence#/tender/demo-tender-001", "Sin documentos perfilados para supplier evidence"),
    ],
)
def test_app_v2_demo_scenarios_smoke(live_server: str, path: str, expected_text: str) -> None:
    with playwright.sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(f"{live_server}{path}", wait_until="networkidle")
        page.wait_for_timeout(250)
        body = page.inner_text("body")
        assert "Demo scenario activo" in body
        assert expected_text in body
        browser.close()


@pytest.mark.parametrize(
    ("path", "expected_text"),
    [
        ("/product-v2/?demo=complete", "Tender explorer"),
        ("/product-v2/?demo=incomplete", "Datos incompletos"),
        ("/product-v2/?demo=partial-extraction#/tender/demo-product-001", "Extracción parcial"),
        ("/product-v2/?demo=no-evidence#/tender/demo-product-001", "Estado de evidencia: sin evidencia trazable"),
        ("/product-v2/?demo=error", "No se pudo cargar la surface de producto"),
    ],
)
def test_product_v2_demo_scenarios_smoke(live_server: str, path: str, expected_text: str) -> None:
    with playwright.sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(f"{live_server}{path}", wait_until="networkidle")
        page.wait_for_timeout(250)
        body = page.inner_text("body")
        assert "Demo scenario activo" in body
        assert expected_text in body
        browser.close()

