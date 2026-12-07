from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool
import structlog

from app.db.database import get_session
from app.logging_config import safe_device_id
from app.models import AlertResponse, DeviceCreate, DeviceResponse, DeviceSummary, ProbeResponse, StatusUpdate
from app.repositories.contracts import DeviceRepository
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe

router = APIRouter()
logger = structlog.get_logger(__name__)


def get_device_repository(
    session: Session = Depends(get_session, scope="function"),
) -> DeviceRepository:
    return SQLAlchemyDeviceRepository(session)


def get_device_service(
    repository: DeviceRepository = Depends(get_device_repository, scope="function"),
) -> DeviceService:
    return DeviceService(repository)


@router.post("/devices", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED,
             responses={409: {"description": "Device ID already exists"}})
def register_device(
    device: DeviceCreate,
    service: DeviceService = Depends(get_device_service, scope="function"),
):
    logger.info("device_registration_requested", device_id=safe_device_id(device.device_id))
    return service.register(device)


@router.get("/devices", response_model=list[DeviceResponse],
            responses={422: {"description": "Invalid list filters or pagination"}})
def list_devices(
    status_filter: Literal["online", "offline"] | None = Query(default=None, alias="status"),
    device_type: Literal["router", "switch", "server"] | None = None,
    search: str | None = None,
    limit: int | None = Query(default=None, ge=1, le=100),
    offset: int | None = Query(default=None, ge=0),
    service: DeviceService = Depends(get_device_service, scope="function"),
):
    return service.list(
        status=status_filter,
        device_type=device_type,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.get("/devices/summary", response_model=DeviceSummary)
def get_device_summary(
    service: DeviceService = Depends(get_device_service, scope="function"),
):
    return service.get_device_summary()


@router.get("/devices/{device_id}", response_model=DeviceResponse,
            responses={404: {"description": "Device not found"}})
def get_device(
    device_id: str,
    service: DeviceService = Depends(get_device_service, scope="function"),
):
    return service.get(device_id)


@router.get("/devices/{device_id}/probe", response_model=ProbeResponse,
            responses={404: {"description": "Device not found"}})
async def probe_device(
    device_id: str,
    service: DeviceService = Depends(get_device_service, scope="function"),
):
    await run_in_threadpool(service.get, device_id)
    return await simulate_device_probe(device_id)


@router.patch("/devices/{device_id}/status", response_model=DeviceResponse,
              responses={404: {"description": "Device not found"}})
def update_device_status(
    device_id: str,
    update: StatusUpdate,
    service: DeviceService = Depends(get_device_service, scope="function"),
):
    return service.update_status(device_id, update)


@router.get("/alerts", response_model=list[AlertResponse])
def list_alerts(
    repository: DeviceRepository = Depends(get_device_repository, scope="function"),
):
    return repository.list_alerts()


@router.get("/health")
def health():
    return {"status": "ok"}