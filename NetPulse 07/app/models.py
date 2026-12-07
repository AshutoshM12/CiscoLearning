from datetime import datetime
from ipaddress import IPv4Address
from typing import Literal

from pydantic import BaseModel, ConfigDict


class DeviceCreate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {
        "device_id": "RTR-101",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.1",
        "status": "online",
    }})

    device_id: str
    name: str
    device_type: Literal["router", "switch", "server"]
    ip_address: IPv4Address
    status: Literal["online", "offline"] = "online"


class DeviceResponse(DeviceCreate):
    pass


class DeviceSummary(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    device_types: list[str]


class ProbeResponse(BaseModel):
    device_id: str
    reachable: bool
    simulated: bool


class StatusUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {"status": "offline"}})

    status: Literal["online", "offline"]


class AlertResponse(BaseModel):
    device_id: str
    message: str
    timestamp: datetime


class DeviceTypeAnalytics(BaseModel):
    device_type: Literal["router", "switch", "server"]
    online_count: int
    offline_count: int


class DeviceAlertAnalytics(BaseModel):
    device_id: str
    device_name: str
    alert_count: int


class LatestAlertAnalytics(BaseModel):
    id: int
    device_id: str
    device_name: str
    message: str
    timestamp: datetime


class DeviceAnalyticsResponse(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    device_type_counts: list[DeviceTypeAnalytics]
    total_alerts: int
    alert_counts_per_device: list[DeviceAlertAnalytics]
    repeated_alert_devices: list[DeviceAlertAnalytics]
    latest_alerts: list[LatestAlertAnalytics]