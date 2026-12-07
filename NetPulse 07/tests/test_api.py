from fastapi.testclient import TestClient

from app.main import app
from app.db.database import get_session, session_unit_of_work


def test_api_workflow(monkeypatch, test_session_factory):
    def override_session():
        yield from session_unit_of_work(test_session_factory)

    monkeypatch.setitem(app.dependency_overrides, get_session, override_session)
    client = TestClient(app)
    device = {"device_id": "RTR-101", "name": "Branch Router", "device_type": "router",
              "ip_address": "192.168.10.1", "status": "online"}
    assert client.get("/health").json() == {"status": "ok"}
    assert client.post("/devices", json=device).status_code == 201
    assert client.post("/devices", json=device).status_code == 409
    assert client.get("/devices").json() == [device]
    assert client.get("/devices?status=online").json() == [device]
    assert client.get("/devices?device_type=router").json() == [device]
    assert client.get("/devices?search=branch").json() == [device]
    assert client.get("/devices/summary").json() == {
        "total_devices": 1,
        "online_count": 1,
        "offline_count": 0,
        "device_types": ["router"],
    }
    assert client.get("/devices/RTR-101").json() == device
    assert client.get("/devices/RTR-101/probe").json() == {
        "device_id": "RTR-101", "reachable": True, "simulated": True,
    }
    assert client.get("/devices/RTR-101").json()["status"] == "online"
    assert client.get("/alerts").json() == []
    assert client.get("/devices/missing").status_code == 404
    assert client.patch("/devices/missing/status", json={"status": "offline"}).status_code == 404
    assert client.patch("/devices/RTR-101/status", json={"status": "invalid"}).status_code == 422
    for _ in range(2):
        response = client.patch("/devices/RTR-101/status", json={"status": "offline"})
        assert response.status_code == 200
        assert response.json()["status"] == "offline"
    assert len(client.get("/alerts").json()) == 1
    assert client.post("/devices", json={**device, "ip_address": "::1"}).status_code == 422
    schema = client.get("/openapi.json").json()
    assert len(schema["paths"]) == 8
    assert "/analytics/devices" in schema["paths"]
    assert "409" in schema["paths"]["/devices"]["post"]["responses"]
    assert "404" in schema["paths"]["/devices/{device_id}"]["get"]["responses"]


def test_device_list_filters_and_pagination(monkeypatch, test_session_factory):
    def override_session():
        yield from session_unit_of_work(test_session_factory)

    monkeypatch.setitem(app.dependency_overrides, get_session, override_session)
    client = TestClient(app)
    devices = [
        {"device_id": "RTR-301", "name": "Cisco Router", "device_type": "router",
         "ip_address": "192.168.30.1", "status": "online"},
        {"device_id": "SW-302", "name": "Floor Switch", "device_type": "switch",
         "ip_address": "10.30.0.2", "status": "offline"},
        {"device_id": "SRV-303", "name": "App Server", "device_type": "server",
         "ip_address": "172.16.30.3", "status": "online"},
    ]
    for device in devices:
        assert client.post("/devices", json=device).status_code == 201

    assert [row["device_id"] for row in client.get("/devices?limit=1&offset=1").json()] == ["SRV-303"]
    assert len(client.get("/devices?offset=1").json()) == 2
    assert [row["device_id"] for row in client.get("/devices?status=offline").json()] == ["SW-302"]
    assert [row["device_id"] for row in client.get("/devices?device_type=router").json()] == ["RTR-301"]
    assert [row["device_id"] for row in client.get("/devices?search=cIsCo").json()] == ["RTR-301"]
    assert client.get("/devices?limit=0").status_code == 422
    assert client.get("/devices?limit=101").status_code == 422
    assert client.get("/devices?offset=-1").status_code == 422