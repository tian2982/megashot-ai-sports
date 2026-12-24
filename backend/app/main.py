from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app.api.health import router as health_router
from backend.app.api.sources import router as sources_router
from backend.app.core.database import init_db

init_db()

app = FastAPI(
    title="MEGASHOT AI Sports API",
    description="MEGASHOT AI 体育直播与制作平台 API",
    version="0.2.0",
)

# Local development only. Restrict origins before public deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api/v1")
app.include_router(sources_router, prefix="/api/v1")


@app.get("/", tags=["system"])
async def root() -> dict[str, str]:
    return {
        "name": "MEGASHOT AI Sports",
        "dashboard": "/dashboard/",
        "api_docs": "/docs",
        "health": "/api/v1/health",
        "video_sources": "/api/v1/sources",
    }


frontend_dir = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/dashboard", StaticFiles(directory=frontend_dir, html=True), name="dashboard")
