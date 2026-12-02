import structlog

from app.events import create_offline_alert
from app.models import AlertResponse, DeviceCreate, DeviceResponse, DeviceStatus, DeviceSummary
from app.repositories.contracts import DeviceRepository

logger = structlog.get_logger("netpulse.service")


class DeviceError(Exception):
    def __init__(self, device_id: str):
        self.device_id = device_id
        super().__init__(device_id)


class DeviceAlreadyExistsError(DeviceError):
    pass


class DeviceNotFoundError(DeviceError):
    pass


class DeviceService:
    def __init__(self, repository: DeviceRepository):
        self.repository = repository

    def register(self, device: DeviceCreate) -> DeviceResponse:
        if self.repository.get_device(device.device_id):
            raise DeviceAlreadyExistsError(device.device_id)
        saved = self.repository.add_device(device)
        logger.info("device_registered", device_id=device.device_id)
        return saved

    def list_devices(self) -> list[DeviceResponse]:
        return self.repository.list_devices()

    def get_device(self, device_id: str) -> DeviceResponse:
        device = self.repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        previous = self.get_device(device_id)
        updated = self.repository.update_status(device_id, status)
        if previous.status != status:
            logger.info("device_status_changed", device_id=device_id)
        if previous.status == "online" and status == "offline":
            create_offline_alert(self.repository, device_id)
            logger.info("offline_alert_created", device_id=device_id)
        return updated

    def list_alerts(self) -> list[AlertResponse]:
        return self.repository.list_alerts()

    def get_device_summary(self) -> DeviceSummary:
        devices = self.repository.list_devices()
        online_count = sum(device.status == "online" for device in devices)
        return DeviceSummary(
            total_devices=len(devices),
            online_count=online_count,
            offline_count=len(devices) - online_count,
            device_types=sorted({device.device_type for device in devices}),
        )
