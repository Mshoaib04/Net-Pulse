import asyncio

import pytest

from app.models import DeviceCreate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError, DeviceService
from app.services.probe import simulate_device_probe


def device(device_id="RTR-101", device_type="router", status="online"):
    return DeviceCreate(
        device_id=device_id,
        name="Device",
        device_type=device_type,
        ip_address="192.168.10.1",
        status=status,
    )


@pytest.fixture
def service():
    return DeviceService(InMemoryDeviceRepository())


def test_summary_and_alert_transition(service):
    assert service.get_device_summary().total_devices == 0
    service.register(device())
    service.register(device("SW-102", "switch"))
    service.register(device("SW-103", "switch", "offline"))
    service.update_status("RTR-101", "offline")
    service.update_status("RTR-101", "offline")
    summary = service.get_device_summary()
    assert summary.model_dump() == {
        "total_devices": 3,
        "online_count": 1,
        "offline_count": 2,
        "device_types": ["router", "switch"],
    }
    assert len(service.list_alerts()) == 1


def test_duplicate_and_missing_device_errors(service):
    service.register(device())
    with pytest.raises(DeviceAlreadyExistsError):
        service.register(device())
    with pytest.raises(DeviceNotFoundError):
        service.get_device("missing")
    with pytest.raises(DeviceNotFoundError):
        service.update_status("missing", "offline")


def test_probe_is_simulated_and_does_not_change_devices(service):
    service.register(device())
    assert asyncio.run(simulate_device_probe("RTR-101")) == {
        "device_id": "RTR-101", "reachable": True, "simulated": True
    }
    assert service.get_device("RTR-101").status == "online"
    assert service.list_alerts() == []
