# MEGASHOT AI Sports

MEGASHOT AI 体育直播与制作平台研发仓库。采用**先跑通基础平台，再逐步接入真实摄像机、AI 跟踪与 vMix**的路线。

## 当前版本：Phase 1 视频源管理

- Web 控制台：摄像机视频源添加、列表、删除与连接检测。
- Python API：FastAPI 接口与健康检查。
- 数据保存：SQLite 本地数据库，默认位于 `data/megashot.db`。
- 视频协议：支持登记 RTSP、RTSPS、RTMP、RTMPS 地址。
- 连接检测：调用系统 FFmpeg 的 `ffprobe` 检查媒体流；未安装时会明确提示。
- 凭据保护：API 列表只返回脱敏地址，不回显用户名、密码、流密钥或 URL 查询参数。

## Windows 10 启动

### 1. 安装依赖

安装 Python 3.10+，在仓库根目录打开 CMD：

```bat
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
```

### 2. 安装 FFmpeg（用于真实连接检测）

确保 `ffprobe.exe` 已加入 Windows PATH。在 CMD 执行：

```bat
ffprobe -version
```

如果提示不是内部或外部命令，说明尚未安装或未配置 PATH。没有 ffprobe 时，平台仍可添加和管理视频源，但不能进行真实流检测。

### 3. 启动 API

```bat
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 4. 打开控制台

启动服务后，直接访问 http://127.0.0.1:8000/dashboard/。控制台由 FastAPI 同源提供，无需单独启动静态网页服务。API 文档：

- API 文档：http://127.0.0.1:8000/docs
- 健康检查：http://127.0.0.1:8000/api/v1/health
- 视频源列表：http://127.0.0.1:8000/api/v1/sources

## 添加摄像机

1. 在控制台填写名称。
2. 选择 RTSP 或 RTMP 等协议。
3. 填入完整视频流地址。
4. 点击“添加视频源”。
5. 点击“检测连接”，查看是否检测到媒体流。

示例地址仅供格式参考，请替换成实际摄像机或服务器地址：

- RTSP：`rtsp://192.168.1.100:554/stream1`
- RTMP：`rtmp://192.168.1.20/live/camera01`

**不要把真实摄像机账号、密码、流密钥提交到公开 GitHub 仓库。** 数据库默认保存在本机并已加入 Git 忽略规则。

## 目录结构

```text
backend/
  app/
    api/
      health.py
      sources.py
    core/
      database.py
    main.py
frontend/
  index.html
  assets/
    app.css
    app.js
docs/
  ROADMAP.md
requirements.txt
```

## 当前边界与下一步

本阶段实现视频源登记、SQLite 持久化、删除和基于 ffprobe 的手动连通性检测。暂不包含持续后台巡检、自动重连、视频预览、AI 推理、NDI 接收或 vMix 控制。

下一阶段建议：增加定时健康巡检、状态变化记录、延迟/码率监测和视频预览。
