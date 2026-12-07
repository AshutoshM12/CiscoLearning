import argparse
from datetime import datetime, timezone
from pathlib import Path
import sqlite3

from sqlalchemy import delete, select
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import AlertRow, DeviceRow

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = PROJECT_ROOT / "netpulse.db"
BACKUP_PATH = PROJECT_ROOT / "evidence" / "hands-on-07" / "03-alert-demo" / "netpulse-before-demo.db"
DEMO_ALERTS = (
    ("RTR-401", "[HANDS-ON-07-DEMO] sample latency event A"),
    ("RTR-401", "[HANDS-ON-07-DEMO] sample packet-loss event B"),
)


def create_backup(database_path: Path, backup_path: Path) -> bool:
    if backup_path.exists():
        return False
    if not database_path.is_file():
        raise FileNotFoundError(f"Database not found: {database_path}")
    backup_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database_path) as source, sqlite3.connect(backup_path) as backup:
        source.backup(backup)
    return True


def seed_demo_alerts(database_path: Path = DATABASE_PATH, backup_path: Path = BACKUP_PATH):
    create_backup(database_path, backup_path)
    from sqlalchemy import create_engine

    engine = create_engine(f"sqlite:///{database_path}")
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    try:
        with session_factory() as session:
            tables = set(Base.metadata.tables)
            if "alerts" not in tables or "devices" not in tables:
                raise RuntimeError("The database does not contain the expected devices and alerts tables.")
            device_ids = set(session.scalars(select(DeviceRow.device_id)).all())
            if any(device_id not in device_ids for device_id, _ in DEMO_ALERTS):
                raise RuntimeError("A demo alert target does not exist; no device data was changed.")

            inserted = 0
            existing = 0
            for device_id, message in DEMO_ALERTS:
                alert = session.scalar(select(AlertRow.id).where(
                    AlertRow.device_id == device_id,
                    AlertRow.message == message,
                ))
                if alert is not None:
                    existing += 1
                    continue
                session.add(AlertRow(
                    device_id=device_id,
                    message=message,
                    timestamp=datetime.now(timezone.utc),
                ))
                inserted += 1
            session.commit()
            return inserted, existing
    finally:
        engine.dispose()


def cleanup_demo_alerts(database_path: Path = DATABASE_PATH):
    from sqlalchemy import create_engine

    engine = create_engine(f"sqlite:///{database_path}")
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    try:
        with session_factory() as session:
            result = session.execute(delete(AlertRow).where(
                AlertRow.message.in_([message for _, message in DEMO_ALERTS])
            ))
            session.commit()
            return result.rowcount or 0
    finally:
        engine.dispose()


def main():
    parser = argparse.ArgumentParser(description="Seed or remove only the marked Hands-on 7 demo alerts.")
    parser.add_argument("--cleanup", action="store_true", help="Remove only the two marked demo alerts.")
    args = parser.parse_args()
    if args.cleanup:
        print(f"Removed {cleanup_demo_alerts()} marked demo alerts.")
    else:
        inserted, existing = seed_demo_alerts()
        print(f"Inserted {inserted} demo alerts; {existing} already existed.")
        print(f"Database backup: {BACKUP_PATH}")


if __name__ == "__main__":
    main()