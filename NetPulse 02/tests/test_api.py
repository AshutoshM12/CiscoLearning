from fastapi.testclient import TestClient

from app.main import app
from app.routes import devices
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceService


def test_api_workflow(monkeypatch):
    repository = InMemoryDeviceRepository()
    monkeypatch.setattr(devices, "repository", repository)
    monkeypatch.setattr(devices, "service", DeviceService(repository))
    client = TestClient(app)
    device = {"device_id": "RTR-101", "name": "Branch Router", "device_type": "router",
              "ip_address": "192.168.10.1", "status": "online"}
    assert client.get("/health").json() == {"status": "ok"}
    assert client.post("/devices", json=device).status_code == 201
    assert client.post("/devices", json=device).status_code == 409
    assert client.get("/devices").json() == [device]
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
    assert len(schema["paths"]) == 7
    assert "409" in schema["paths"]["/devices"]["post"]["responses"]
    assert "404" in schema["paths"]["/devices/{device_id}"]["get"]["responses"]