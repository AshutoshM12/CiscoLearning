from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.db.database import get_session, session_unit_of_work
from app.db.models import AlertRow, DeviceRow
from app.main import app
from app.repositories.analytics_repository import AnalyticsRepository


def _insert_device(session, device_id, device_type, status):
    session.add(DeviceRow(
        device_id=device_id,
        name=f"{device_id} device",
        device_type=device_type,
        ip_address="192.0.2.1",
        status=status,
    ))


def _insert_alert(session, device_id, message, timestamp):
    session.add(AlertRow(device_id=device_id, message=message, timestamp=timestamp))


def test_analytics_aggregates_joins_repeats_and_latest(test_session_factory):
    older = datetime(2026, 1, 1, tzinfo=timezone.utc)
    newer = older + timedelta(minutes=5)
    with test_session_factory() as session:
        _insert_device(session, "RTR-103", "router", "offline")
        _insert_device(session, "SW-104", "switch", "online")
        _insert_device(session, "SRV-105", "server", "online")
        _insert_alert(session, "RTR-103", "DEMO alert one", older)
        _insert_alert(session, "RTR-103", "DEMO alert two", newer)
        session.commit()

        result = AnalyticsRepository(session).get_device_analytics()

    assert (result.total_devices, result.online_count, result.offline_count) == (3, 2, 1)
    assert [(row.device_type, row.online_count, row.offline_count)
            for row in result.device_type_counts] == [
        ("router", 0, 1), ("switch", 1, 0), ("server", 1, 0),
    ]
    assert result.total_alerts == 2
    assert {row.device_id: row.alert_count for row in result.alert_counts_per_device} == {
        "RTR-103": 2, "SW-104": 0, "SRV-105": 0,
    }
    assert [(row.device_id, row.alert_count) for row in result.repeated_alert_devices] == [
        ("RTR-103", 2),
    ]
    assert [(row.device_id, row.message) for row in result.latest_alerts] == [
        ("RTR-103", "DEMO alert two"),
    ]


def test_analytics_empty_database(test_session_factory):
    with test_session_factory() as session:
        result = AnalyticsRepository(session).get_device_analytics()

    assert result.total_devices == 0
    assert result.online_count == result.offline_count == result.total_alerts == 0
    assert result.alert_counts_per_device == []
    assert result.repeated_alert_devices == []
    assert result.latest_alerts == []
    assert len(result.device_type_counts) == 3


def test_analytics_endpoint_uses_isolated_database(monkeypatch, test_session_factory):
    def override_session():
        yield from session_unit_of_work(test_session_factory)

    monkeypatch.setitem(app.dependency_overrides, get_session, override_session)
    client = TestClient(app)
    response = client.get("/analytics/devices")
    app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 200
    payload = response.json()
    assert payload["total_devices"] == 0
    assert [row["device_type"] for row in payload["device_type_counts"]] == [
        "router", "switch", "server",
    ]
    assert payload["latest_alerts"] == []