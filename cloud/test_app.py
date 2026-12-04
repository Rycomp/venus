from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_network_is_honest_when_gateway_is_not_configured(monkeypatch):
    monkeypatch.setattr("app.PUBLIC_ENDPOINT", "")
    response = client.get("/v1/network")
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Venus-Test"
    assert body["state"] == "waiting_for_gateway"
    assert body["endpoint"] is None
