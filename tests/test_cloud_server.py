from fastapi.testclient import TestClient

from cloud_server import app as server


def configure_test_server(monkeypatch, tmp_path):
    monkeypatch.setattr(server, "DB_PATH", tmp_path / "test.sqlite3")
    monkeypatch.setattr(server, "ENROLLMENT_KEY", "test-enrollment-key-123456789")
    monkeypatch.setattr(server, "ADMIN_KEY", "test-admin-key-1234567890")


def test_health_and_network_metadata():
    client = TestClient(server.app)
    assert client.get("/health").json()["ok"] is True
    network = client.get("/v1/network").json()
    assert network["subnet"] == "10.77.0.0/24"
    assert network["wifi"] is False
    assert network["packet_routing"] is False


def test_enroll_heartbeat_list_and_revoke(monkeypatch, tmp_path):
    configure_test_server(monkeypatch, tmp_path)
    client = TestClient(server.app)

    response = client.post(
        "/v1/devices/register",
        headers={"X-Venus-Enrollment-Key": server.ENROLLMENT_KEY},
        json={"name": "Test PC"},
    )
    assert response.status_code == 201
    payload = response.json()
    device_id = payload["device"]["id"]
    token = payload["device_token"]
    assert payload["device"]["address"].startswith("10.77.0.")
    assert "token_hash" not in payload["device"]

    auth = {"Authorization": f"Bearer {token}"}
    assert client.get("/v1/devices/me", headers=auth).status_code == 200
    assert client.post("/v1/devices/heartbeat", headers=auth, json={}).status_code == 200

    admin = {"X-Venus-Admin-Key": server.ADMIN_KEY}
    devices = client.get("/v1/devices", headers=admin)
    assert devices.status_code == 200
    assert any(item["id"] == device_id for item in devices.json()["devices"])

    revoked = client.delete(f"/v1/devices/{device_id}", headers=admin)
    assert revoked.status_code == 200
    assert client.get("/v1/devices/me", headers=auth).status_code == 401


def test_registration_rejects_bad_enrollment_key(monkeypatch, tmp_path):
    configure_test_server(monkeypatch, tmp_path)
    client = TestClient(server.app)
    response = client.post(
        "/v1/devices/register",
        headers={"X-Venus-Enrollment-Key": "wrong"},
        json={"name": "Test PC"},
    )
    assert response.status_code == 403
