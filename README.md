# MEGASHOT AI Sports

MEGASHOT AI 体育直播与制作平台研发仓库。采用**先跑通基础平台，再逐步接入真实摄像机、AI 跟踪与 vMix**的路线。

## 当前版本：Phase 3 浏览器画面监看（首版）

- Web 控制台：摄像机视频源添加、列表、删除、立即检测和检测历史。
- Python API：FastAPI 接口与健康检查。
- 数据保存：SQLite 本地数据库，默认位于 `data/megashot.db`。
- 视频协议：支持登记 RTSP、RTSPS、RTMP、RTMPS 地址。
- 自动巡检：后台按周期检查已启用的视频源，默认 60 秒一次。
- 并发保护：自动巡检最多同时检测 4 路，避免大量摄像机同时占满本机资源。
- 历史记录：保存每次检测的状态、时间、错误摘要和媒体流基础信息。
- 连接检测：调用系统 FFmpeg 的 `ffprobe`；未安装时会明确提示。
- 凭据保护：API 列表只返回脱敏地址，不回显用户名、密码、流密钥或 URL 查询参数。\n- 网页画面监看：本机 FFmpeg 将单路 RTSP / RTMP 转为 HLS，浏览器可查看画面；首版用于监看，通常有数秒延迟。

## Windows 10 启动

在仓库根目录打开 CMD：

```bat
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
```

确保 `ffmpeg.exe` 和 `ffprobe.exe` 均已加入 Windows PATH，并分别执行 `ffmpeg -version`、`ffprobe -version` 验证。没有 ffprobe 时，视频源仍可登记，但真实连通性检测不可用；没有 ffmpeg 时，网页画面监看不可用。

启动：

```bat
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

浏览器打开：

- 控制台：http://127.0.0.1:8000/dashboard/
- API 文档：http://127.0.0.1:8000/docs
- 健康检查：http://127.0.0.1:8000/api/v1/health
- 巡检配置：http://127.0.0.1:8000/api/v1/monitor

## 自动巡检配置

默认每 60 秒巡检一次，最多 4 路并发。可在启动服务前设置环境变量：

```bat
set MEGASHOT_MONITOR_INTERVAL=30
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

间隔最小限制为 15 秒。巡检只处理 enabled=true 的视频源。每次检测都会写入 SQLite 历史表，可通过 `GET /api/v1/sources/{source_id}/history` 查询最近记录。

## 添加摄像机

在控制台填写名称、协议和完整视频流地址。示例仅供格式参考：

- RTSP：`rtsp://192.168.1.100:554/stream1`
- RTMP：`rtmp://192.168.1.20/live/camera01`

**不要把真实摄像机账号、密码、流密钥提交到公开 GitHub 仓库。** 当前 SQLite 数据库中的原始视频流 URL 尚未加密；请保护本机数据库文件，不要共享或上传。

## 当前技术边界

本阶段完成视频源登记、手动检测、后台定时巡检、并发限制和检测历史。它是连通性/媒体流探测，不是持续解码监看：不会保证发现两次巡检之间的瞬时断流，也不会自动重启摄像机或上游推流服务。

浏览器不能原生播放 RTSP/RTMP。下一步需单独评估 WebRTC（低延迟）或 HLS（部署简单但延迟较高）的预览网关。实际预览会增加解码、转码和网络负载，应先做单路验证。

## 目录结构

```text
backend/app/
  api/health.py
  api/sources.py
  core/database.py
  main.py
frontend/
  index.html
  assets/app.css
  assets/app.js
docs/ROADMAP.md
```
