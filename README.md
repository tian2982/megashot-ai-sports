# MEGASHOT AI Sports

MEGASHOT AI 体育直播与制作平台的研发仓库。项目采用**先跑通基础平台，再逐步接入真实摄像机、AI 跟踪与 vMix**的路线。

## 当前阶段：基础骨架

- Web 控制台：展示系统状态、视频源接入状态与后续功能入口。
- Python API：提供健康检查与基础系统信息接口。
- 视频接入规划：预留 RTSP、RTMP、NDI 等接入适配层；当前版本不声称已实现真实拉流。
- 制作联动规划：后续接入 vMix、自动导播、字幕和回放控制。

## 技术路线

| 层级 | 当前/计划技术 |
|---|---|
| Web 控制台 | HTML、CSS、原生 JavaScript（免前端构建） |
| API 服务 | Python 3.10+、FastAPI、Uvicorn |
| 视频接入 | RTSP / RTMP / NDI 适配器（分阶段实现） |
| AI 能力 | 目标检测、运动员跟踪、镜头决策（后续接入） |
| 制作联动 | vMix API、字幕、回放（后续接入） |

## Windows 10 快速启动

1. 安装 Python 3.10 或更高版本。
2. 在仓库根目录打开 CMD：

```bat
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
uvicorn backend.app.main:app --reload
```

3. 浏览器访问：
   - 控制台：打开 `frontend/index.html`
   - API 文档：http://127.0.0.1:8000/docs
   - 健康检查：http://127.0.0.1:8000/api/v1/health

## 目录结构

```text
backend/
  app/
    api/          # HTTP API 路由
    core/         # 配置与基础设施
    main.py       # FastAPI 入口
frontend/
  index.html      # 控制台页面
  assets/
    app.css
    app.js
docs/
  ROADMAP.md      # 研发路线与阶段边界
requirements.txt
```

## 开发原则

- 优先支持 Windows 10，尽量减少本地依赖。
- 每个阶段保持可运行，不把规划中的功能描述为已实现。
- 摄像机协议、AI 算法和 vMix 控制分别解耦，避免绑定单一设备。
- 不要把摄像机密码、服务器密钥或其他凭据提交到公开仓库；使用环境变量。

## 当前状态

本仓库目前是可启动的基础骨架，不包含真实视频解码、AI 推理或 vMix 控制实现。
