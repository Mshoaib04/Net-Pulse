import re
import time
import traceback
from contextlib import asynccontextmanager
from uuid import uuid4

import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.db import database, models
from app.config import CORS_ORIGINS
from app.logging_config import configure_logging
from app.routes.auth import router as auth_router
from app.routes.devices import router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError

logger = structlog.get_logger("netpulse.http")
SAFE_ID = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    database.Base.metadata.create_all(bind=database.engine)
    yield


app = FastAPI(title="NetPulse", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_credentials=False,
                   allow_methods=["GET", "POST", "PATCH"], allow_headers=["Authorization", "Content-Type", "X-Request-ID"])
app.include_router(auth_router)
app.include_router(router)


@app.middleware("http")
async def request_tracing(request: Request, call_next):
    structlog.contextvars.clear_contextvars()
    incoming = request.headers.get("X-Request-ID", "")
    request_id = incoming if SAFE_ID.fullmatch(incoming) else uuid4().hex
    request.state.request_id = request_id
    structlog.contextvars.bind_contextvars(request_id=request_id)
    start = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response
    except Exception as exc:
        frames = traceback.extract_tb(exc.__traceback__)
        logger.error(
            "request_failed",
            error_type=type(exc).__name__,
            stack_trace=[f"{frame.filename}:{frame.lineno} in {frame.name}" for frame in frames],
        )
        raise
    finally:
        route = request.scope.get("route")
        path = getattr(route, "path", request.url.path)
        logger.info(
            "request_completed", method=request.method, path=path, status_code=status_code,
            duration_ms=round((time.perf_counter() - start) * 1000, 3),
        )
        structlog.contextvars.clear_contextvars()


def domain_error_response(exc: DeviceAlreadyExistsError | DeviceNotFoundError, status_code: int):
    fields = {"error_type": type(exc).__name__}
    if SAFE_ID.fullmatch(exc.device_id):
        fields["device_id"] = exc.device_id
    logger.warning("domain_error", **fields)
    detail = "Device already exists" if status_code == 409 else "Device not found"
    return JSONResponse(status_code=status_code, content={"detail": f"{detail}: {exc.device_id}"})


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"detail": "Invalid request"})


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal Server Error"},
        headers={"X-Request-ID": request.state.request_id, "X-Content-Type-Options": "nosniff",
                 "X-Frame-Options": "DENY", "Referrer-Policy": "strict-origin-when-cross-origin"},
    )


@app.exception_handler(DeviceAlreadyExistsError)
async def already_exists_handler(request: Request, exc: DeviceAlreadyExistsError):
    return domain_error_response(exc, 409)


@app.exception_handler(DeviceNotFoundError)
async def not_found_handler(request: Request, exc: DeviceNotFoundError):
    return domain_error_response(exc, 404)


@app.get("/health")
def health():
    return {"status": "ok"}
