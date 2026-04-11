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
    assert "Explainable Ops Dashboard" in response.text
    assert "Lineage simple" in response.text
