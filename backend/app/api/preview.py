import os
import shutil
import subprocess
import time
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from backend.app.api.sources import find_source

router = APIRouter()
PREVIEW_ROOT = Path(os.getenv("MEGASHOT_PREVIEW_DIR", "data/previews")).resolve()
PROCESSES: dict[str, subprocess.Popen] = {}
PLAYLISTS: dict[str, Path] = {}


def stop_preview(source_id: str) -> None:
    process = PROCESSES.pop(source_id, None)
    if process and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=2)
    folder = PLAYLISTS.pop(source_id, None)
    if folder and folder.exists():
        shutil.rmtree(folder, ignore_errors=True)


@router.post("/sources/{source_id}/preview/start", tags=["video preview"])
def start_preview(source_id: str) -> dict:
    source = find_source(source_id)
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise HTTPException(
            status_code=503,
            detail="本机未找到 ffmpeg.exe。请安装 FFmpeg 并加入 Windows PATH，然后重启服务。",
        )
    stop_preview(source_id)
    folder = PREVIEW_ROOT / uuid.uuid4().hex
    folder.mkdir(parents=True, exist_ok=True)
    playlist = folder / "index.m3u8"
    segment_pattern = str(folder / "segment_%05d.ts")
    command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
    if source["protocol"] in {"rtsp", "rtsps"}:
        command += ["-rtsp_transport", "tcp"]
    command += [
        "-i", source["url"], "-an", "-c:v", "libx264",
        "-preset", "ultrafast", "-tune", "zerolatency",
        "-pix_fmt", "yuv420p", "-g", "50", "-sc_threshold", "0",
        "-f", "hls", "-hls_time", "2", "-hls_list_size", "5",
        "-hls_base_url", f"/api/v1/sources/{source_id}/preview/",
        "-hls_flags", "delete_segments+append_list+omit_endlist",
        "-hls_segment_filename", segment_pattern, str(playlist),
    ]
    try:
        process = subprocess.Popen(
            command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except OSError as exc:
        shutil.rmtree(folder, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"无法启动 FFmpeg：{exc}") from exc
    PROCESSES[source_id] = process
    PLAYLISTS[source_id] = folder

    deadline = time.monotonic() + 12
    while time.monotonic() < deadline:
        if process.poll() is not None:
            stop_preview(source_id)
            raise HTTPException(
                status_code=502,
                detail="FFmpeg 已退出，未能生成预览。请检查视频流地址、网络、鉴权及 FFmpeg 是否包含 libx264。",
            )
        if playlist.exists() and playlist.stat().st_size > 0:
            return {
                "status": "starting",
                "playlist": f"/api/v1/sources/{source_id}/preview/playlist",
                "message": "预览流已生成，正在加载画面。",
            }
        time.sleep(0.25)
    stop_preview(source_id)
    raise HTTPException(
        status_code=504,
        detail="等待视频画面超时（12秒）。请确认摄像机正在推流且本机可以访问该地址。",
    )


@router.get("/sources/{source_id}/preview/playlist", tags=["video preview"])
def preview_playlist(source_id: str):
    folder = PLAYLISTS.get(source_id)
    if not folder:
        raise HTTPException(status_code=404, detail="该视频源尚未启动预览")
    playlist = folder / "index.m3u8"
    if not playlist.is_file():
        raise HTTPException(status_code=503, detail="预览正在建立，请稍后重试")
    return FileResponse(
        playlist, media_type="application/vnd.apple.mpegurl",
        headers={"Cache-Control": "no-store"},
    )


@router.get("/sources/{source_id}/preview/{filename}", tags=["video preview"])
def preview_segment(source_id: str, filename: str):
    if not filename.endswith(".ts") or "/" in filename or "\\\\" in filename:
        raise HTTPException(status_code=400, detail="无效的视频分片名称")
    folder = PLAYLISTS.get(source_id)
    path = folder / filename if folder else None
    if not path or not path.is_file():
        raise HTTPException(status_code=404, detail="视频分片不存在或预览已停止")
    return FileResponse(path, media_type="video/mp2t", headers={"Cache-Control": "no-store"})


@router.post("/sources/{source_id}/preview/stop", tags=["video preview"])
def end_preview(source_id: str) -> dict:
    stop_preview(source_id)
    return {"stopped": True, "id": source_id}


def stop_all_previews() -> None:
    for source_id in list(PROCESSES):
        stop_preview(source_id)
