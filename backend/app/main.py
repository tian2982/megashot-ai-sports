import asyncio
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app.api.health import router as health_router
from backend.app.api.preview import router as preview_router, stop_all_previews
from backend.app.api.sources import probe_source
from backend.app.api.sources import router as sources_router
from backend.app.core.database import get_connection, init_db

init_db()

app = FastAPI(
    title="MEGASHOT AI Sports API",
    description="MEGASHOT AI 体育直播与制作平台 API",
    version="0.4.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api/v1")
app.include_router(sources_router, prefix="/api/v1")
app.include_router(preview_router, prefix="/api/v1")


async def health_monitor() -> None:
    interval = max(15, int(os.getenv("MEGASHOT_MONITOR_INTERVAL", "60")))
    semaphore = asyncio.Semaphore(4)

    async def check_one(source_id: str) -> None:
        async with semaphore:
            try:
                await asyncio.to_thread(probe_source, source_id)
            except Exception:
                pass

    while True:
        with get_connection() as connection:
            rows = connection.execute(
                "SELECT id FROM video_sources WHERE enabled=1"
            ).fetchall()
        if rows:
            await asyncio.gather(*(check_one(row["id"]) for row in rows))
        await asyncio.sleep(interval)


@app.on_event("startup")
async def start_health_monitor() -> None:
    app.state.health_monitor_task = asyncio.create_task(health_monitor())


@app.on_event("shutdown")
async def stop_health_monitor() -> None:
    task = getattr(app.state, "health_monitor_task", None)
    if task:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
    stop_all_previews()


@app.get("/api/v1/monitor", tags=["system"])
def monitor_status() -> dict:
    return {
        "enabled": True,
        "interval_seconds": max(15, int(os.getenv("MEGASHOT_MONITOR_INTERVAL", "60"))),
        "max_concurrency": 4,
        "note": "仅巡检已启用视频源；检测依赖本机 ffprobe。",
    }


@app.get("/", tags=["system"])
async def root() -> dict[str, str]:
    return {
        "name": "MEGASHOT AI Sports",
        "dashboard": "/dashboard/",
        "api_docs": "/docs",
        "health": "/api/v1/health",
        "video_sources": "/api/v1/sources",
        "monitor": "/api/v1/monitor",
    }


frontend_dir = Path(__file__).resolve().parents[2] / "frontend"
preview_dir = Path(os.getenv("MEGASHOT_PREVIEW_DIR", "data/previews"))
preview_dir.mkdir(parents=True, exist_ok=True)
app.mount("/dashboard", StaticFiles(directory=frontend_dir, html=True), name="dashboard")
