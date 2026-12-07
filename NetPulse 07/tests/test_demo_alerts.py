import sqlite3
from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import AlertRow, DeviceRow
from scripts.seed_demo_alerts import (
    DEMO_ALERTS,
    cleanup_demo_alerts,
    seed_demo_alerts,
)


def test_demo_seed_is_repeatable_and_cleanup_is_limited(tmp_path):
    database_path = tmp_path / "learner.db"
    backup_path = tmp_path / "evidence" / "before-demo.db"
    engine = create_engine(f"sqlite:///{database_path}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    with factory() as session:
        session.add_all([
            DeviceRow(device_id="RTR-401", name="Existing Router", device_type="router",
                      ip_address="192.0.2.1", status="offline"),
            AlertRow(device_id="RTR-401", message="Pre-existing alert",
                     timestamp=datetime(2026, 1, 1)),
        ])
        session.commit()
    engine.dispose()

    assert seed_demo_alerts(database_path, backup_path) == (2, 0)
    assert seed_demo_alerts(database_path, backup_path) == (0, 2)
    with sqlite3.connect(database_path) as connection:
        assert connection.execute("select count(*) from devices").fetchone()[0] == 1
        assert connection.execute("select count(*) from alerts").fetchone()[0] == 3
        assert connection.execute(
            "select count(*) from alerts where message like '[HANDS-ON-07-DEMO]%'"
        ).fetchone()[0] == len(DEMO_ALERTS)
        with sqlite3.connect(backup_path) as backup:
            assert backup.execute("select count(*) from alerts").fetchone()[0] == 1

    assert cleanup_demo_alerts(database_path) == 2
    with sqlite3.connect(database_path) as connection:
        assert connection.execute("select count(*) from devices").fetchone()[0] == 1
        assert connection.execute("select count(*) from alerts").fetchone()[0] == 1