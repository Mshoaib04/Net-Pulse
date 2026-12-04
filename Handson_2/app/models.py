from datetime import datetime
from ipaddress import IPv4Address
from typing import Literal

from pydantic import BaseModel, Field

DeviceType = Literal["router", "switch", "server"]
DeviceStatus = Literal["online", "offline"]


class DeviceCreate(BaseModel):
    device_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(min_length=1, max_length=200)
    device_type: DeviceType
    ip_address: IPv4Address
    status: DeviceStatus = "online"

    model_config = {
        "json_schema_extra": {"examples": [{
            "device_id": "RTR-101", "name": "Branch Router", "device_type": "router",
            "ip_address": "192.168.10.1", "status": "online",
        }]}
    }


class DeviceResponse(DeviceCreate):
    pass


class StatusUpdate(BaseModel):
    status: DeviceStatus

    model_config = {"json_schema_extra": {"examples": [{"status": "offline"}]}}


class AlertResponse(BaseModel):
    device_id: str
    message: str
    timestamp: datetime


class DeviceSummary(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    device_types: list[DeviceType]
