from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.db.database import Base, engine
from app.db.models import AlertRow, DeviceRow
from app.routes.devices import router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError


@asynccontextmanager
async def lifespan(application: FastAPI):
	_ = (DeviceRow, AlertRow)
	Base.metadata.create_all(bind=engine)
	yield


app = FastAPI(title="NetPulse", version="1.0.0", lifespan=lifespan)
app.include_router(router)


@app.exception_handler(DeviceAlreadyExistsError)
async def device_already_exists_handler(request, error: DeviceAlreadyExistsError):
	return JSONResponse(status_code=409, content={"detail": "Device ID already exists"})


@app.exception_handler(DeviceNotFoundError)
async def device_not_found_handler(request, error: DeviceNotFoundError):
	return JSONResponse(status_code=404, content={"detail": "Device not found"})