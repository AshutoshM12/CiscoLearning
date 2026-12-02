from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


DeviceStatus = Literal["online", "offline"]
DeviceType = Literal["router", "switch", "server"]


class DeviceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    device_type: DeviceType
    ip_address: str = Field(min_length=1, max_length=45)
    status: DeviceStatus = "online"


class DeviceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    device_type: str
    ip_address: str
    status: DeviceStatus
