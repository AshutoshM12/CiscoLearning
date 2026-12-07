from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import AlertRow, DeviceRow
from app.models import DeviceCreate, StatusUpdate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService


def main() -> None:
    _ = (AlertRow,)
    with TemporaryDirectory(prefix="netpulse-crud-") as temp_dir:
        database_path = Path(temp_dir) / "crud-demo.db"
        engine = create_engine(
            f"sqlite:///{database_path}",
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(bind=engine)
        factory = sessionmaker(bind=engine, expire_on_commit=False)

        with factory() as session:
            service = DeviceService(SQLAlchemyDeviceRepository(session))
            service.register(DeviceCreate(
                device_id="DEMO-001", name="Demo Server", device_type="server",
                ip_address="192.168.50.10",
            ))
            session.commit()
            print("CREATE: registered DEMO-001")

        with factory() as session:
            service = DeviceService(SQLAlchemyDeviceRepository(session))
            print(f"READ: {service.get('DEMO-001').name}")
            service.update_status("DEMO-001", StatusUpdate(status="offline"))
            session.commit()
            print("UPDATE: changed DEMO-001 to offline")

        with factory() as session:
            row = session.get(DeviceRow, "DEMO-001")
            session.delete(row)
            session.commit()
            print("DELETE: removed DEMO-001 with Session.delete()")

        engine.dispose()


if __name__ == "__main__":
    main()