import json
import shutil
import subprocess
import uuid
from datetime import datetime, timezone
from urllib.parse import urlsplit, urlunsplit

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from backend.app.core.database import get_connection

router = APIRouter()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def validate_source_url(value: str) -> str:
    try:
        parsed = urlsplit(value.strip())
        hostname = parsed.hostname
        parsed.port  # Validate that an explicitly supplied port is numeric and in range.
    except ValueError as exc:
        raise ValueError("视频源地址格式不正确") from exc
    if parsed.scheme.lower() not in {"rtsp", "rtsps", "rtmp", "rtmps"}:
        raise ValueError("仅支持 RTSP、RTSPS、RTMP、RTMPS 地址")
    if not hostname:
        raise ValueError("视频源地址必须包含主机名或 IP")
    if any(char.isspace() for char in value):
        raise ValueError("视频源地址不能包含空格")
    return value.strip()


def public_url(value: str) -> str:
    """Return a display-safe URL; never expose credentials, stream keys or query tokens."""
    parsed = urlsplit(value)
    host = parsed.hostname or ""
    if parsed.port:
        host = f"{host}:{parsed.port}"
    path = "/…" if parsed.path else ""
    suffix = "?…" if parsed.query else ""
    return urlunsplit((parsed.scheme, host, path, suffix, ""))


def serialize(row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "protocol": row["protocol"],
        "url": public_url(row["url"]),
        "enabled": bool(row["enabled"]),
        "status": row["status"],
        "last_checked": row["last_checked"],
        "last_error": row["last_error"],
        "created_at": row["created_at"],
    }


class SourceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    protocol: str
    url: str
    enabled: bool = True

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("名称不能为空")
        return value

    @field_validator("protocol")
    @classmethod
    def valid_protocol(cls, value: str) -> str:
        value = value.lower().strip()
        if value not in {"rtsp", "rtsps", "rtmp", "rtmps"}:
            raise ValueError("协议必须为 RTSP、RTSPS、RTMP 或 RTMPS")
        return value

    @field_validator("url")
    @classmethod
    def valid_url(cls, value: str) -> str:
        return validate_source_url(value)

    def check_protocol_matches_url(self) -> None:
        if urlsplit(self.url).scheme.lower() != self.protocol:
            raise ValueError("所选协议与地址开头的协议不一致")


class SourceUpdate(SourceCreate):
    pass


def find_source(source_id: str):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM video_sources WHERE id = ?", (source_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="未找到该视频源")
    return row


@router.get("/sources", tags=["video sources"])
def list_sources() -> dict:
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM video_sources ORDER BY created_at DESC"
        ).fetchall()
    return {"items": [serialize(row) for row in rows], "total": len(rows)}


@router.post("/sources", status_code=status.HTTP_201_CREATED, tags=["video sources"])
def create_source(payload: SourceCreate) -> dict:
    try:
        payload.check_protocol_matches_url()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    source_id = str(uuid.uuid4())
    created_at = utc_now()
    with get_connection() as connection:
        connection.execute(
            """INSERT INTO video_sources
               (id, name, protocol, url, enabled, status, created_at)
               VALUES (?, ?, ?, ?, ?, 'unknown', ?)""",
            (source_id, payload.name, payload.protocol, payload.url,
             int(payload.enabled), created_at),
        )
        connection.commit()
    return serialize(find_source(source_id))


@router.put("/sources/{source_id}", tags=["video sources"])
def update_source(source_id: str, payload: SourceUpdate) -> dict:
    find_source(source_id)
    try:
        payload.check_protocol_matches_url()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    with get_connection() as connection:
        connection.execute(
            """UPDATE video_sources
               SET name = ?, protocol = ?, url = ?, enabled = ?,
                   status = 'unknown', last_checked = NULL, last_error = NULL
               WHERE id = ?""",
            (payload.name, payload.protocol, payload.url,
             int(payload.enabled), source_id),
        )
        connection.commit()
    return serialize(find_source(source_id))


@router.delete("/sources/{source_id}", tags=["video sources"])
def delete_source(source_id: str) -> dict:
    find_source(source_id)
    with get_connection() as connection:
        connection.execute("DELETE FROM video_sources WHERE id = ?", (source_id,))
        connection.commit()
    return {"deleted": True, "id": source_id}


@router.post("/sources/{source_id}/probe", tags=["video sources"])
def probe_source(source_id: str) -> dict:
    row = find_source(source_id)
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        result_status = "tool_missing"
        error = "服务器未安装 FFmpeg/ffprobe，无法进行真实连通性检测"
        details = []
    else:
        command = [
            ffprobe, "-v", "error", "-rw_timeout", "6000000",
            "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate",
            "-of", "json", row["url"],
        ]
        try:
            completed = subprocess.run(
                command, capture_output=True, text=True, timeout=9, check=False
            )
            if completed.returncode == 0:
                parsed = json.loads(completed.stdout or "{}")
                details = parsed.get("streams", [])
                if details:
                    result_status, error = "online", None
                else:
                    result_status, error = "offline", "已连接，但未检测到有效媒体流"
            else:
                result_status, error, details = "offline", "连接失败：请检查地址、网络、防火墙和鉴权", []
        except subprocess.TimeoutExpired:
            result_status, error, details = "offline", "连接超时：请检查摄像机网络和推流状态", []
        except (OSError, json.JSONDecodeError):
            result_status, error, details = "offline", "检测失败：请检查 FFmpeg 安装及视频源配置", []

    checked_at = utc_now()
    with get_connection() as connection:
        connection.execute(
            "UPDATE video_sources SET status = ?, last_checked = ?, last_error = ? WHERE id = ?",
            (result_status, checked_at, error, source_id),
        )
        connection.commit()
    updated = find_source(source_id)
    response = serialize(updated)
    response["probe"] = {
        "status": result_status,
        "checked_at": checked_at,
        "error": error,
        "streams": details,
    }
    return response
