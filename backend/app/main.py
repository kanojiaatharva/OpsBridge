import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

load_dotenv(Path(__file__).resolve().parents[2] / ".env", override=False)

from app.database import init_db
from app.routers import actions, audit, authentication, core, investigations


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="OpsBridge API",
    description="Evidence-backed operations exceptions, investigations, and safe sandbox actions.",
    version="0.1.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def correlation_id_middleware(request: Request, call_next):
    request.state.correlation_id = request.headers.get("X-Correlation-ID", f"req-{uuid.uuid4().hex}")
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = request.state.correlation_id
    return response


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        headers=exc.headers,
        content={
            "error": {
                "code": {
                    401: "UNAUTHENTICATED",
                    403: "FORBIDDEN",
                    404: "NOT_FOUND",
                    409: "INVALID_STATE",
                    422: "VALIDATION_ERROR",
                }.get(exc.status_code, "REQUEST_FAILED"),
                "message": str(exc.detail),
                "correlation_id": getattr(request.state, "correlation_id", None),
                "retryable": exc.status_code >= 500,
            }
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Request did not match the expected schema.",
                "details": jsonable_encoder(exc.errors()),
                "correlation_id": getattr(request.state, "correlation_id", None),
                "retryable": False,
            }
        },
    )


@app.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "opsbridge-api",
        "version": "0.1.0",
    }


app.include_router(authentication.router, prefix="/api/v1")
app.include_router(core.router, prefix="/api/v1")
app.include_router(investigations.router, prefix="/api/v1")
app.include_router(actions.router, prefix="/api/v1")
app.include_router(audit.router, prefix="/api/v1")
