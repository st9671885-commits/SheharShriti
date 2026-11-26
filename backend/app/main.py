from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.database import DATABASE_NAME, MONGODB_URI, database_is_online, init_database
from app.routes.reports import router as reports_router
from app.routes.departments import router as departments_router
from app.routes.field_teams import router as field_teams_router
from app.routes.evidence import router as evidence_router
from app.routes.feedback import router as feedback_router
from app.routes.oversight import router as oversight_router


# =========================================================
# SheharShriti FastAPI Application
# =========================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once when the backend starts: connect to MongoDB.
    try:
        init_database()
        print(f"[SheharShriti] MongoDB connected: {MONGODB_URI} / {DATABASE_NAME}")
    except Exception as error:
        raise RuntimeError(
            "Cannot connect to MongoDB at "
            f"{MONGODB_URI}. Start MongoDB (the Windows service named "
            "'MongoDB') and check that MongoDB Compass can connect to the "
            f"same address. Details: {error}"
        ) from error
    yield


app = FastAPI(
    lifespan=lifespan,
    title="SheharShriti Civic Intelligence API",
    description=(
        "AI-powered civic intelligence and public "
        "infrastructure accountability platform."
    ),
    version="1.0.0",
)


# =========================================================
# CORS Configuration
# =========================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================================
# Readable validation errors (HTTP 422)
# =========================================================
# FastAPI's default 422 body is a hard-to-read list. This keeps the
# same status code but adds a plain-English message that the React
# pages can show directly (they read detail.message).

@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    problems = []

    for error in exc.errors():
        location = ".".join(
            str(part) for part in error.get("loc", []) if part != "body"
        )
        problems.append(f"{location or 'request'}: {error.get('msg', 'invalid value')}")

    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "detail": {
                "message": "Invalid request data - " + "; ".join(problems),
                "errors": problems,
            },
        },
    )


# =========================================================
# API Routers
# =========================================================

app.include_router(reports_router)
app.include_router(departments_router)
app.include_router(field_teams_router)
app.include_router(evidence_router)
app.include_router(feedback_router)
app.include_router(oversight_router)


# =========================================================
# Root + health
# =========================================================

@app.get("/")
def root():
    return {
        "message": "SheharShriti API is running",
        "status": "online",
        "version": "1.0.0",
    }


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "database": "connected" if database_is_online() else "unreachable",
        "database_name": DATABASE_NAME,
    }
