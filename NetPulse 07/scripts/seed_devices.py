import sys
from pathlib import Path

from sqlalchemy import or_, select

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.database import SessionLocal
from app.db.models import DeviceRow
from app.logging_config import configure_logging
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService


SEED_DEVICES = [
    {"device_id": "RTR-601", "name": "Cisco-Core-Router-01", "device_type": "router", "ip_address": "192.168.60.11", "status": "online"},
    {"device_id": "RTR-602", "name": "Branch-Router-02", "device_type": "router", "ip_address": "192.168.60.12", "status": "offline"},
    {"device_id": "RTR-603", "name": "Office-Router-03", "device_type": "router", "ip_address": "192.168.60.13", "status": "online"},
    {"device_id": "RTR-604", "name": "Edge-Router-04", "device_type": "router", "ip_address": "192.168.60.14", "status": "online"},
    {"device_id": "RTR-605", "name": "Lab-Router-05", "device_type": "router", "ip_address": "192.168.60.15", "status": "offline"},
    {"device_id": "SW-601", "name": "Cisco-Edge-Switch-01", "device_type": "switch", "ip_address": "10.20.60.21", "status": "online"},
    {"device_id": "SW-602", "name": "Floor-Switch-02", "device_type": "switch", "ip_address": "10.20.60.22", "status": "online"},
    {"device_id": "SW-603", "name": "Branch-Switch-03", "device_type": "switch", "ip_address": "10.20.60.23", "status": "offline"},
    {"device_id": "SW-604", "name": "Lab-Switch-04", "device_type": "switch", "ip_address": "10.20.60.24", "status": "online"},
    {"device_id": "SW-605", "name": "Access-Switch-05", "device_type": "switch", "ip_address": "10.20.60.25", "status": "online"},
    {"device_id": "SRV-601", "name": "App-Server-01", "device_type": "server", "ip_address": "172.16.60.31", "status": "online"},
    {"device_id": "SRV-602", "name": "Database-Server-02", "device_type": "server", "ip_address": "172.16.60.32", "status": "online"},
    {"device_id": "SRV-603", "name": "Backup-Server-03", "device_type": "server", "ip_address": "172.16.60.33", "status": "offline"},
    {"device_id": "SRV-604", "name": "File-Server-04", "device_type": "server", "ip_address": "172.16.60.34", "status": "online"},
    {"device_id": "SRV-605", "name": "Monitoring-Server-05", "device_type": "server", "ip_address": "172.16.60.35", "status": "online"},
]


def main() -> None:
    configure_logging()
    inserted = 0
    skipped = 0
    with SessionLocal.begin() as session:
        repository = SQLAlchemyDeviceRepository(session)
        service = DeviceService(repository)
        for record in SEED_DEVICES:
            existing = session.scalar(
                select(DeviceRow).where(or_(
                    DeviceRow.device_id == record["device_id"],
                    DeviceRow.name == record["name"],
                    DeviceRow.ip_address == record["ip_address"],
                ))
            )
            if existing is not None:
                skipped += 1
                continue
            service.register(DeviceCreate(**record))
            inserted += 1
    print(f"Seed complete: inserted={inserted}, skipped={skipped}")


if __name__ == "__main__":
    main()