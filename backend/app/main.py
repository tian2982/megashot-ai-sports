from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.health import router as health_router

app = FastAPI(
    title="MEGASHOT AI Sports API",
    description="MEGASHOT AI 体育直播与制作平台基础 API",
    version="0.1.0",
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


@app.get("/", tags=["system"])
async def root() -> dict[str, str]:
    return {
        "name": "MEGASHOT AI Sports",
        "api_docs": "/docs",
        "health": "/api/v1/health",
    }
