from fastapi.testclient import TestClient
import structlog

from app.logging_config import configure_logging, redact_sensitive_fields
from app.main import app
from app.models import DeviceCreate, StatusUpdate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceService


def test_request_id_is_returned_and_added_to_completion_log(capfd):
    configure_logging()
    client = TestClient(app)
    response = client.get("/health", headers={"X-Request-ID": "lab-trace-test"})
    output = capfd.readouterr().err

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "lab-trace-test"
    assert '"event": "request_completed"' in output
    assert '"request_id": "lab-trace-test"' in output
    assert '"status_code": 200' in output


def test_invalid_request_id_is_replaced():
    client = TestClient(app)
    response = client.get("/health", headers={"X-Request-ID": "not a safe id"})

    request_id = response.headers["X-Request-ID"]
    assert response.status_code == 200
    assert len(request_id) == 32
    assert all(character in "0123456789abcdef" for character in request_id)


def test_redaction_masks_sensitive_fields_and_keeps_safe_fields():
    event = redact_sensitive_fields(None, "info", {
        "event": "redaction_demo",
        "Token": "DEMO-DO-NOT-USE",
        "device_id": "RTR-TEST",
        "metadata": {"API_KEY": "fake-key"},
    })

    assert event["Token"] == "***"
    assert event["metadata"]["API_KEY"] == "***"
    assert event["device_id"] == "RTR-TEST"


def test_status_and_alert_events_share_bound_request_id(caplog):
    configure_logging()
    caplog.set_level("INFO", logger="app")
    structlog.contextvars.bind_contextvars(request_id="lab-trace-test")
    service = DeviceService(InMemoryDeviceRepository())
    service.register(DeviceCreate(
        device_id="RTR-TEST", name="Test Router", device_type="router",
        ip_address="192.168.10.90",
    ))
    service.update_status("RTR-TEST", StatusUpdate(status="offline"))
    events = [record.msg for record in caplog.records if isinstance(record.msg, dict)]
    structlog.contextvars.clear_contextvars()

    status_event = next(event for event in events if event["event"] == "device_status_changed")
    alert_event = next(event for event in events if event["event"] == "offline_alert_created")
    assert status_event["request_id"] == "lab-trace-test"
    assert alert_event["request_id"] == "lab-trace-test"