from ipaddress import ip_address
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


DeviceStatus = Literal["online", "offline"]
DeviceType = Literal["router", "switch", "server"]


class DeviceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    device_type: DeviceType
    ip_address: str = Field(min_length=1, max_length=45)
    status: DeviceStatus = "online"

    @field_validator("name", mode="before")
    @classmethod
    def trim_name(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("ip_address")
    @classmethod
    def validate_ip_address(cls, value: str) -> str:
        return str(ip_address(value.strip()))


class DeviceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    device_type: str
    ip_address: str
    status: DeviceStatus
