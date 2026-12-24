const apiStatus = document.getElementById("api-status");
async function checkApi() {
  try {
    const response = await fetch("http://127.0.0.1:8000/api/v1/health", { cache: "no-store" });
    if (!response.ok) throw new Error("API unavailable");
    const data = await response.json();
    apiStatus.textContent = "API 已连接 · " + data.version;
    document.querySelector(".pulse").style.background = "#53d6c5";
  } catch {
    apiStatus.textContent = "API 未连接 · 请先启动后端服务";
  }
}
checkApi();
