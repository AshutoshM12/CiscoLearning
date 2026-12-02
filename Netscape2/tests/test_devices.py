import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import DEFAULT_PAGE_SIZE, app
from app.models import Device


@pytest.fixture
def client(monkeypatch):
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(bind=test_engine)
    monkeypatch.setattr("app.main.engine", test_engine)

    def override_get_db():
        with TestingSession() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestingSession() as db:
        for index in range(25):
            db.add(
                Device(
                    id=f"device-{index:02}",
                    name=f"Device-{index:02}",
                    device_type="router" if index % 2 == 0 else "switch",
                    ip_address=f"192.168.1.{index + 1}",
                    status="online" if index % 2 == 0 else "offline",
                )
            )
        db.commit()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


def test_list_returns_all_matching_devices_without_pagination(client):
    response = client.get("/devices")
    assert response.status_code == 200
    assert len(response.json()) == 25
    assert [item["id"] for item in response.json()] == sorted(item["id"] for item in response.json())


def test_filters_can_be_combined(client):
    response = client.get("/devices?status=offline&device_type=switch&search=Device-")
    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [
        "device-01", "device-03", "device-05", "device-07", "device-09",
        "device-11", "device-13", "device-15", "device-17", "device-19",
        "device-21", "device-23",
    ]


def test_offset_without_limit_uses_default_page_size(client):
    response = client.get("/devices?offset=2")
    assert response.status_code == 200
    assert len(response.json()) == DEFAULT_PAGE_SIZE
    assert response.json()[0]["id"] == "device-02"


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1"])
def test_invalid_pagination_returns_422(client, query):
    assert client.get(f"/devices?{query}").status_code == 422


def test_request_id_is_preserved_and_returned(client):
    response = client.get("/devices", headers={"X-Request-ID": "test-request-123"})
    assert response.headers["X-Request-ID"] == "test-request-123"


def test_registration_generates_id_and_persists(client):
    payload = {
        "name": " Chennai-Edge-Router ",
        "device_type": "router",
        "ip_address": "192.168.80.10",
    }
    response = client.post("/devices", json=payload)
    assert response.status_code == 201
    device = response.json()
    from uuid import UUID

    UUID(device["id"])
    assert device["name"] == "Chennai-Edge-Router"
    assert device["status"] == "online"
    assert client.get("/devices?search=Chennai").json() == [device]


@pytest.mark.parametrize(
    "changes",
    [
        {"name": ""},
        {"name": "   "},
        {"name": "x" * 121},
        {"device_type": "firewall"},
        {"ip_address": "999.1.1.1"},
        {"ip_address": "not-an-ip"},
        {"status": "unknown"},
    ],
)
def test_registration_rejects_invalid_fields(client, changes):
    payload = {
        "name": "New Device",
        "device_type": "server",
        "ip_address": "192.168.80.10",
    }
    response = client.post("/devices", json=payload | changes)
    assert response.status_code == 422
    assert response.json()["detail"]
    assert len(client.get("/devices").json()) == 25


@pytest.mark.parametrize(
    "changes",
    [{"name": "Device-00"}, {"ip_address": "192.168.1.1"}],
)
def test_duplicate_registration_returns_conflict_without_changes(client, changes):
    response = client.post(
        "/devices",
        json={
            "name": "New Device",
            "device_type": "router",
            "ip_address": "192.168.80.10",
        } | changes,
        headers={"X-Request-ID": "duplicate-test"},
    )
    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]
    assert response.headers["X-Request-ID"] == "duplicate-test"
    assert len(client.get("/devices").json()) == 25


@pytest.mark.parametrize(
    ("query", "expected_ids"),
    [
        ("search=dEvIcE-02", ["device-02"]),
        ("search=NoSuchDevice", []),
        ("device_type=server", []),
        ("search=Device-02&status=offline", []),
        ("limit=3&offset=2", ["device-02", "device-03", "device-04"]),
    ],
)
def test_search_empty_results_and_explicit_pagination(client, query, expected_ids):
    response = client.get(f"/devices?{query}")
    assert response.status_code == 200
    assert [device["id"] for device in response.json()] == expected_ids
