import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import DEFAULT_PAGE_SIZE, app
from app.models import Device


@pytest.fixture
def client():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(bind=test_engine)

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
