// Fetch live server health when the starter dashboard loads
document.addEventListener("DOMContentLoaded", async () => {
    const statusEl = document.getElementById("health-status");
    if (!statusEl) return;

    try {
        const response = await fetch("/api/health");
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        const data = await response.json();
        statusEl.textContent =
            `Online — ${data.app} v${data.version} running in "${data.environment}" mode.`;
    } catch (error) {
        statusEl.textContent =
            `Could not reach /api/health (${error.message}).`;
    }
});
