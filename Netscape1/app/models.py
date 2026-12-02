import uuid

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    device_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    ip_address: Mapped[str] = mapped_column(String(45), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="online", index=True)
