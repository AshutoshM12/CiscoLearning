import structlog

from app.events import create_offline_alert
from app.logging_config import safe_device_id
from app.models import DeviceCreate, DeviceResponse, DeviceSummary, StatusUpdate
from app.repositories.contracts import DeviceRepository

logger = structlog.get_logger(__name__)
DEFAULT_PAGE_SIZE = 20


class DeviceAlreadyExistsError(Exception):
    pass


class DeviceNotFoundError(Exception):
    pass


class DeviceService:
    def __init__(self, repository: DeviceRepository):
        self.repository = repository

    def register(self, device: DeviceCreate) -> DeviceResponse:
        if self.repository.get_device(device.device_id) is not None:
            raise DeviceAlreadyExistsError(device.device_id)
        registered = self.repository.add_device(device)
        logger.info("device_registered", device_id=safe_device_id(device.device_id))
        return registered

    def list(
        self,
        status: str | None = None,
        device_type: str | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> list[DeviceResponse]:
        devices = self.repository.list_devices()
        if status is not None:
            devices = [device for device in devices if device.status == status]
        if device_type is not None:
            devices = [device for device in devices if device.device_type == device_type]
        if search:
            query = search.casefold()
            devices = [
                device for device in devices
                if query in device.name.casefold()
                or query in device.device_id.casefold()
                or query in str(device.ip_address).casefold()
            ]
        devices.sort(key=lambda device: device.device_id)
        if limit is None and offset is None:
            return devices
        page_size = limit if limit is not None else DEFAULT_PAGE_SIZE
        start = offset if offset is not None else 0
        return devices[start:start + page_size]

    def get_device_summary(self) -> DeviceSummary:
        devices = self.repository.list_devices()
        statuses = [device.status for device in devices]
        status_counts = {
            "online": statuses.count("online"),
            "offline": statuses.count("offline"),
        }
        device_types = {device.device_type for device in devices}
        return DeviceSummary(
            total_devices=len(devices),
            online_count=status_counts["online"],
            offline_count=status_counts["offline"],
            device_types=sorted(device_types),
        )

    def get(self, device_id: str) -> DeviceResponse:
        device = self.repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def update_status(self, device_id: str, update: StatusUpdate) -> DeviceResponse:
        previous = self.get(device_id)
        updated = self.repository.update_status(device_id, update.status)
        if previous.status != updated.status:
            logger.info(
                "device_status_changed",
                device_id=safe_device_id(device_id),
                previous_status=previous.status,
                status=updated.status,
            )
            if previous.status == "online" and updated.status == "offline":
                create_offline_alert(self.repository, device_id)
        return updated