const API_BASE = "/api/v1";
const apiStatus = document.getElementById("api-status");
const rows = document.getElementById("source-rows");
const notice = document.getElementById("notice");
const form = document.getElementById("source-form");
const saveButton = document.getElementById("save-btn");
const previewPanel = document.getElementById("preview-panel");
const previewVideo = document.getElementById("preview-video");
const previewStatus = document.getElementById("preview-status");
const videoPlaceholder = document.getElementById("video-placeholder");
let activePreviewId = null;
let hlsPlayer = null;

function showNotice(message, isError = false) {
  notice.textContent = message;
  notice.className = "notice visible" + (isError ? " error" : "");
}

function makeCell(text, className) {
  const cell = document.createElement("td");
  cell.textContent = text ?? "—";
  if (className) cell.className = className;
  return cell;
}

function statusLabel(status) {
  return ({
    unknown: "未检测", online: "在线", offline: "离线 / 连接失败",
    tool_missing: "缺少 ffprobe"
  })[status] || status || "未知";
}

function renderSources(items) {
  rows.replaceChildren();
  document.getElementById("source-total").textContent = String(items.length);
  document.getElementById("source-online").textContent =
    String(items.filter(x => x.status === "online").length);

  if (!items.length) {
    const tr = document.createElement("tr");
    const td = makeCell("还没有视频源，请在上方添加第一台摄像机。", "empty");
    td.colSpan = 6;
    tr.append(td);
    rows.append(tr);
    return;
  }

  for (const source of items) {
    const tr = document.createElement("tr");
    tr.append(makeCell(source.name), makeCell(source.protocol.toUpperCase()), makeCell(source.url));
    const statusCell = document.createElement("td");
    const pill = document.createElement("span");
    pill.className = "status-pill " + source.status;
    pill.textContent = statusLabel(source.status);
    statusCell.append(pill);
    tr.append(statusCell);
    tr.append(makeCell(source.last_checked ? new Date(source.last_checked).toLocaleString() : "尚未检测"));

    const actions = document.createElement("td");
    const actionWrap = document.createElement("div");
    actionWrap.className = "row-actions";
    const previewButton = document.createElement("button");
    previewButton.className = "mini-button preview-button";
    previewButton.textContent = "画面监看";
    previewButton.addEventListener("click", () => startPreview(source.id, source.name, previewButton));
    const probeButton = document.createElement("button");
    probeButton.className = "mini-button";
    probeButton.textContent = "立即检测";
    probeButton.addEventListener("click", () => probeSource(source.id, probeButton));
    const historyButton = document.createElement("button");
    historyButton.className = "mini-button";
    historyButton.textContent = "检测历史";
    historyButton.addEventListener("click", () => showHistory(source.id, source.name));
    const deleteButton = document.createElement("button");
    deleteButton.className = "mini-button danger";
    deleteButton.textContent = "删除";
    deleteButton.addEventListener("click", () => deleteSource(source.id, source.name));
    actionWrap.append(previewButton, probeButton, historyButton, deleteButton);
    actions.append(actionWrap);
    tr.append(actions);
    rows.append(tr);
  }
}

async function loadHlsLibrary() {
  if (window.Hls) return;
  await new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = "https://cdn.jsdelivr.net/npm/hls.js@1.5.20/dist/hls.min.js";
    script.onload = resolve;
    script.onerror = () => reject(new Error("HLS 播放组件加载失败。请检查浏览器网络后刷新页面。"));
    document.head.append(script);
  });
}

async function startPreview(id, name, button) {
  button.disabled = true;
  button.textContent = "启动中…";
  await stopPreview(false);
  previewPanel.hidden = false;
  document.getElementById("preview-title").textContent = name + " · 画面监看";
  previewStatus.textContent = "正在调用本机 FFmpeg 拉流并生成网页预览…";
  videoPlaceholder.hidden = false;
  videoPlaceholder.textContent = "正在等待视频画面…";
  previewPanel.scrollIntoView({ behavior: "smooth", block: "center" });
  try {
    const response = await fetch(API_BASE + "/sources/" + encodeURIComponent(id) + "/preview/start", { method: "POST" });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "启动预览失败");
    activePreviewId = id;
    const playlistUrl = API_BASE + "/sources/" + encodeURIComponent(id) + "/preview/playlist";
    await loadHlsLibrary();
    if (previewVideo.canPlayType("application/vnd.apple.mpegurl")) {
      previewVideo.src = playlistUrl;
    } else if (window.Hls && window.Hls.isSupported()) {
      hlsPlayer = new window.Hls({ lowLatencyMode: false, backBufferLength: 30 });
      hlsPlayer.loadSource(playlistUrl);
      hlsPlayer.attachMedia(previewVideo);
      hlsPlayer.on(window.Hls.Events.MANIFEST_PARSED, () => previewVideo.play().catch(() => {}));
      hlsPlayer.on(window.Hls.Events.ERROR, (_event, info) => {
        if (info.fatal) previewStatus.textContent = "视频播放异常：" + info.details;
      });
    } else {
      throw new Error("当前浏览器不支持 HLS 播放。");
    }
    previewVideo.onplaying = () => {
      videoPlaceholder.hidden = true;
      previewStatus.textContent = "正在播放 · HLS 预览（数秒延迟）";
    };
    previewVideo.onerror = () => {
      previewStatus.textContent = "视频加载失败，请检查 FFmpeg 输出及摄像机流。";
    };
    previewStatus.textContent = data.message || "预览流已启动，正在加载画面…";
  } catch (error) {
    previewStatus.textContent = error.message || "启动预览失败";
    videoPlaceholder.textContent = error.message || "启动预览失败";
    showNotice(error.message || "启动预览失败", true);
  } finally {
    button.disabled = false;
    button.textContent = "画面监看";
  }
}

async function stopPreview(hidePanel = true) {
  const oldId = activePreviewId;
  activePreviewId = null;
  if (hlsPlayer) {
    hlsPlayer.destroy();
    hlsPlayer = null;
  }
  previewVideo.pause();
  previewVideo.removeAttribute("src");
  previewVideo.load();
  if (oldId) {
    try {
      await fetch(API_BASE + "/sources/" + encodeURIComponent(oldId) + "/preview/stop", { method: "POST" });
    } catch {}
  }
  if (hidePanel) previewPanel.hidden = true;
}

async function loadSources() {
  try {
    const response = await fetch(API_BASE + "/sources");
    if (!response.ok) throw new Error("API 请求失败");
    const data = await response.json();
    renderSources(data.items || []);
    apiStatus.textContent = "API 已连接 · v0.4.0 · 自动巡检运行中";
    document.querySelector(".pulse").style.background = "#53d6c5";
  } catch {
    apiStatus.textContent = "API 未连接 · 请启动后端服务";
    document.querySelector(".pulse").style.background = "#e4b85d";
    rows.replaceChildren();
    const tr = document.createElement("tr");
    const td = makeCell("无法连接 API。请先启动 FastAPI 服务。", "empty");
    td.colSpan = 6;
    tr.append(td);
    rows.append(tr);
  }
}

form.addEventListener("submit", async event => {
  event.preventDefault();
  const payload = {
    name: document.getElementById("source-name").value.trim(),
    protocol: document.getElementById("source-protocol").value,
    url: document.getElementById("source-url").value.trim(),
    enabled: true
  };
  if (!payload.url.toLowerCase().startsWith(payload.protocol + "://")) {
    showNotice("协议与地址不匹配，请检查地址开头，例如 rtsp:// 或 rtmp://。", true);
    return;
  }
  saveButton.disabled = true;
  saveButton.textContent = "正在保存…";
  try {
    const response = await fetch(API_BASE + "/sources", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "保存失败");
    form.reset();
    showNotice("视频源已保存。后台将按设定周期自动巡检。");
    await loadSources();
  } catch (error) {
    showNotice(error.message || "保存失败，请检查 API 服务。", true);
  } finally {
    saveButton.disabled = false;
    saveButton.textContent = "添加视频源";
  }
});

async function probeSource(id, button) {
  button.disabled = true;
  button.textContent = "检测中…";
  try {
    const response = await fetch(API_BASE + "/sources/" + encodeURIComponent(id) + "/probe", { method: "POST" });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "检测失败");
    if (data.probe.status === "online") {
      const stream = data.probe.streams[0];
      const detail = stream ? "（" + [stream.codec_name, stream.width && stream.height ? stream.width + "×" + stream.height : "", stream.r_frame_rate ? stream.r_frame_rate + " fps" : ""].filter(Boolean).join(" · ") + "）" : "";
      showNotice("连接成功：" + data.name + " 已检测到媒体流 " + detail);
    } else {
      showNotice(data.probe.error || statusLabel(data.status), true);
    }
    await loadSources();
  } catch (error) {
    showNotice(error.message || "检测失败。", true);
  } finally {
    button.disabled = false;
    button.textContent = "立即检测";
  }
}

async function showHistory(id, name) {
  try {
    const response = await fetch(API_BASE + "/sources/" + encodeURIComponent(id) + "/history?limit=20");
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "读取历史失败");
    if (!data.items.length) {
      showNotice(name + " 暂无检测记录。");
      return;
    }
    const lines = data.items.map(item =>
      new Date(item.checked_at).toLocaleString() + " · " + statusLabel(item.status) + (item.error ? " · " + item.error : "")
    );
    showNotice(name + " 最近检测记录：" + lines.join("；"));
  } catch (error) {
    showNotice(error.message || "读取历史失败。", true);
  }
}

async function deleteSource(id, name) {
  if (!window.confirm("确定删除视频源“" + name + "”吗？")) return;
  if (activePreviewId === id) await stopPreview();
  try {
    const response = await fetch(API_BASE + "/sources/" + encodeURIComponent(id), { method: "DELETE" });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "删除失败");
    showNotice("已删除视频源：" + name);
    await loadSources();
  } catch (error) {
    showNotice(error.message || "删除失败。", true);
  }
}

document.getElementById("refresh-btn").addEventListener("click", loadSources);
document.getElementById("close-preview").addEventListener("click", () => stopPreview());
loadSources();
setInterval(loadSources, 15000);
