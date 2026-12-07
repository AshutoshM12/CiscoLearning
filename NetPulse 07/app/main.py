import re
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse
import structlog
from structlog.contextvars import bind_contextvars, clear_contextvars

from app.db.database import Base, engine
from app.db.models import AlertRow, DeviceRow
from app.logging_config import configure_logging, safe_device_id
from app.routes.analytics import router as analytics_router
from app.routes.devices import router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError

_REQUEST_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI):
	configure_logging()
	_ = (DeviceRow, AlertRow)
	Base.metadata.create_all(bind=engine)
	yield


app = FastAPI(title="NetPulse", version="1.0.0", lifespan=lifespan)
app.include_router(router)
app.include_router(analytics_router)


@app.middleware("http")
async def request_context_middleware(request, call_next):
	clear_contextvars()
	client_request_id = request.headers.get("X-Request-ID", "")
	request_id = (
		client_request_id
		if _REQUEST_ID_PATTERN.fullmatch(client_request_id)
		else uuid.uuid4().hex
	)
	bind_contextvars(request_id=request_id)
	started_at = time.perf_counter()
	status_code = 500
	try:
		response = await call_next(request)
		status_code = response.status_code
		response.headers["X-Request-ID"] = request_id
		return response
	except Exception as error:
		logger.exception("request_failed", error_type=type(error).__name__)
		raise
	finally:
		route = request.scope.get("route")
		path = getattr(route, "path", request.url.path)
		logger.info(
			"request_completed",
			method=request.method,
			path=path,
			status_code=status_code,
			duration_ms=round((time.perf_counter() - started_at) * 1000, 3),
		)
		clear_contextvars()


@app.exception_handler(DeviceAlreadyExistsError)
async def device_already_exists_handler(request, error: DeviceAlreadyExistsError):
	logger.warning(
		"domain_error",
		error_type=type(error).__name__,
		device_id=safe_device_id(error.args[0] if error.args else ""),
	)
	return JSONResponse(status_code=409, content={"detail": "Device ID already exists"})


@app.exception_handler(DeviceNotFoundError)
async def device_not_found_handler(request, error: DeviceNotFoundError):
	logger.warning(
		"domain_error",
		error_type=type(error).__name__,
		device_id=safe_device_id(error.args[0] if error.args else ""),
	)
	return JSONResponse(status_code=404, content={"detail": "Device not found"})