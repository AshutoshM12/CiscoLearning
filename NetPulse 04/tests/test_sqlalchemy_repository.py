import pytest

from app.db.database import session_unit_of_work
from app.models import DeviceCreate, StatusUpdate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


def test_crud_summary_alert_and_persistence(test_session_factory):
    with test_session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.register(DeviceCreate(device_id="RTR-101", name="Branch Router",
                                      device_type="router", ip_address="192.168.10.1"))
        service.register(DeviceCreate(device_id="SW-102", name="Floor Switch",
                                      device_type="switch", ip_address="192.168.10.2"))
        assert service.get_device_summary().device_types == ["router", "switch"]
        service.update_status("RTR-101", StatusUpdate(status="offline"))
        service.update_status("RTR-101", StatusUpdate(status="offline"))
        session.commit()

    with test_session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        assert service.get("RTR-101").status == "offline"
        assert len(service.list()) == 2
        assert len(service.repository.list_alerts()) == 1


def test_duplicate_and_missing_domain_errors(test_session_factory):
    with test_session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        device = DeviceCreate(device_id="RTR-101", name="Branch Router",
                              device_type="router", ip_address="192.168.10.1")
        service.register(device)
        session.commit()
        with pytest.raises(DeviceAlreadyExistsError):
            service.register(device)
        with pytest.raises(DeviceNotFoundError):
            service.get("missing")


def test_status_and_alert_roll_back_together(test_session_factory):
    with test_session_factory() as session:
        DeviceService(SQLAlchemyDeviceRepository(session)).register(
            DeviceCreate(device_id="RTR-101", name="Branch Router",
                         device_type="router", ip_address="192.168.10.1")
        )
        session.commit()

    unit_of_work = session_unit_of_work(test_session_factory)
    session = next(unit_of_work)
    DeviceService(SQLAlchemyDeviceRepository(session)).update_status(
        "RTR-101", StatusUpdate(status="offline")
    )
    with pytest.raises(RuntimeError):
        unit_of_work.throw(RuntimeError("simulated failure before commit"))

    with test_session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        assert service.get("RTR-101").status == "online"
        assert service.repository.list_alerts() == []