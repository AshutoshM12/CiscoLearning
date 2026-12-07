import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import AlertRow, DeviceRow


@pytest.fixture
def test_session_factory(tmp_path):
    _ = (AlertRow, DeviceRow)
    engine = create_engine(
        f"sqlite:///{tmp_path / 'test-netpulse.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    yield factory
    engine.dispose()