from app.models import AlertResponse, DeviceCreate, DeviceResponse, DeviceStatus


class InMemoryDeviceRepository:
    def __init__(self):
        self._devices: dict[str, DeviceResponse] = {}
        self._alerts: list[AlertResponse] = []

    def add_device(self, device: DeviceCreate) -> DeviceResponse:
        saved = DeviceResponse(**device.model_dump())
        self._devices[saved.device_id] = saved
        return saved.model_copy()

    def list_devices(self) -> list[DeviceResponse]:
        return [device.model_copy() for device in self._devices.values()]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        device = self._devices.get(device_id)
        return device.model_copy() if device else None

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        self._devices[device_id] = self._devices[device_id].model_copy(update={"status": status})
        return self._devices[device_id].model_copy()

    def save_alert(self, alert: AlertResponse) -> None:
        self._alerts.append(alert.model_copy())

    def list_alerts(self) -> list[AlertResponse]:
        return [alert.model_copy() for alert in self._alerts]
