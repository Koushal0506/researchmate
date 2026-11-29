document.addEventListener("DOMContentLoaded", () => {
    // Initialize Lucide icons
    if (typeof lucide !== "undefined") {
        lucide.createIcons();
    }

    // Mobile sidebar drawer controls
    const sidebar = document.getElementById("sidebar");
    const backdrop = document.getElementById("sidebar-backdrop");
    const menuToggle = document.getElementById("menu-toggle");
    const menuClose = document.getElementById("menu-close");
    const navItems = document.querySelectorAll(".nav-item");

    function openSidebar() {
        sidebar.classList.add("open");
        backdrop.classList.add("open");
    }

    function closeSidebar() {
        sidebar.classList.remove("open");
        backdrop.classList.remove("open");
    }

    if (menuToggle) {
        menuToggle.addEventListener("click", openSidebar);
    }
    if (menuClose) {
        menuClose.addEventListener("click", closeSidebar);
    }
    if (backdrop) {
        backdrop.addEventListener("click", closeSidebar);
    }

    // Highlight active sidebar item on click and close mobile drawer
    navItems.forEach((item) => {
        item.addEventListener("click", () => {
            navItems.forEach((nav) => nav.classList.remove("active"));
            item.classList.add("active");
            closeSidebar();
        });
    });

    // Research depth selector toggle
    const depthButtons = document.querySelectorAll(".depth-btn");
    let selectedDepth = "standard";

    depthButtons.forEach((btn) => {
        btn.addEventListener("click", () => {
            depthButtons.forEach((b) => {
                b.classList.remove("active");
                b.setAttribute("aria-pressed", "false");
            });
            btn.classList.add("active");
            btn.setAttribute("aria-pressed", "true");
            selectedDepth = btn.dataset.depth || "standard";
        });
    });

    // Agent status helpers
    const AGENT_LABELS = {
        idle: "Idle",
        pending: "Pending",
        running: "Running...",
        completed: "Completed",
        failed: "Failed",
    };

    function updateAgentStatuses(statuses) {
        Object.entries(statuses).forEach(([agentKey, state]) => {
            const card = document.querySelector(`.agent-card[data-agent="${agentKey}"]`);
            if (!card) return;
            const badge = card.querySelector(".agent-state");
            card.classList.toggle("running", state === "running");
            if (badge) {
                badge.className = `agent-state ${state}`;
                badge.textContent = AGENT_LABELS[state] || state;
            }
        });
    }

    // Form and report elements
    const researchForm = document.getElementById("research-form");
    const topicInput = document.getElementById("research-topic");
    const startBtn = document.getElementById("start-research-btn");
    const feedbackEl = document.getElementById("form-feedback");

    const reportEmptyState = document.getElementById("report-empty-state");
    const reportContent = document.getElementById("report-content");
    const reportTopicLabel = document.getElementById("report-topic-label");
    const reportDepthBadge = document.getElementById("report-depth-badge");
    const reportBody = document.getElementById("report-body");
    const copyReportBtn = document.getElementById("copy-report-btn");
    const downloadPdfBtn = document.getElementById("download-pdf-btn");

    // History elements
    const historyList = document.getElementById("history-list");
    const historyEmptyState = document.getElementById("history-empty-state");
    const historyError = document.getElementById("history-error");
    const refreshHistoryBtn = document.getElementById("refresh-history-btn");

    let currentReport = null;

    function showFeedback(type, message) {
        feedbackEl.className = `form-feedback ${type}`;
        feedbackEl.textContent = message;
    }

    function setLoading(isLoading) {
        startBtn.disabled = isLoading;
        topicInput.disabled = isLoading;
        depthButtons.forEach((b) => {
            b.disabled = isLoading;
        });
        const btnLabel = startBtn.querySelector("span");
        if (btnLabel) {
            btnLabel.textContent = isLoading ? "Running Agents..." : "Start Research";
        }
    }

    function displayReport(reportData) {
        currentReport = reportData;
        reportTopicLabel.textContent = reportData.topic;
        const depth = reportData.depth || "standard";
        reportDepthBadge.textContent = depth.charAt(0).toUpperCase() + depth.slice(1);
        reportBody.textContent = reportData.report;
        reportEmptyState.classList.add("hidden");
        reportContent.classList.remove("hidden");
        if (copyReportBtn) copyReportBtn.disabled = false;
        if (downloadPdfBtn) downloadPdfBtn.disabled = false;
    }

    function formatDate(isoStr) {
        if (!isoStr) return "";
        const date = new Date(isoStr);
        if (Number.isNaN(date.getTime())) return isoStr;
        return date.toLocaleString();
    }

    function renderHistory(items) {
        historyList.innerHTML = "";
        if (!items || items.length === 0) {
            historyList.classList.add("hidden");
            historyEmptyState.classList.remove("hidden");
            return;
        }

        historyEmptyState.classList.add("hidden");
        historyList.classList.remove("hidden");

        items.forEach((item) => {
            const row = document.createElement("div");
            row.className = "history-item";

            const info = document.createElement("div");
            info.className = "history-item-info";

            const title = document.createElement("p");
            title.className = "history-item-title";
            title.textContent = item.topic;

            const meta = document.createElement("p");
            meta.className = "history-item-meta";
            const depthLabel = (item.depth || "standard").toUpperCase();
            meta.textContent = `${depthLabel} • ${formatDate(item.created_at)}`;

            info.appendChild(title);
            info.appendChild(meta);

            const actions = document.createElement("div");
            actions.className = "history-item-actions";

            const viewBtn = document.createElement("button");
            viewBtn.type = "button";
            viewBtn.className = "btn-secondary";
            viewBtn.textContent = "View";
            viewBtn.addEventListener("click", () => {
                displayReport(item);
                document.getElementById("report-preview").scrollIntoView({ behavior: "smooth" });
            });

            const deleteBtn = document.createElement("button");
            deleteBtn.type = "button";
            deleteBtn.className = "btn-danger-ghost";
            deleteBtn.textContent = "Delete";
            deleteBtn.addEventListener("click", () => deleteHistoryItem(item.id));

            actions.appendChild(viewBtn);
            actions.appendChild(deleteBtn);

            row.appendChild(info);
            row.appendChild(actions);
            historyList.appendChild(row);
        });
    }

    const API_BASE = (window.RESEARCHMATE_API_BASE || "").replace(/\/$/, "");

    // Load saved research history on startup
    async function loadHistory() {
        historyError.classList.add("hidden");
        try {
            const response = await fetch(`${API_BASE}/api/history`);
            const result = await response.json();
            if (!response.ok) {
                historyError.textContent = result.error || "Unable to load research history.";
                historyError.classList.remove("hidden");
                renderHistory([]);
                return;
            }
            renderHistory(result.data || []);
        } catch {
            historyError.textContent = "Unable to connect to the history API.";
            historyError.classList.remove("hidden");
        }
    }

    async function deleteHistoryItem(id) {
        try {
            const response = await fetch(`${API_BASE}/api/history/${id}`, { method: "DELETE" });
            if (!response.ok) {
                const err = await response.json();
                historyError.textContent = err.error || "Failed to delete report.";
                historyError.classList.remove("hidden");
                return;
            }
            if (currentReport && currentReport.id === id) {
                currentReport.id = null;
            }
            await loadHistory();
        } catch {
            historyError.textContent = "Unable to delete report right now.";
            historyError.classList.remove("hidden");
        }
    }

    if (refreshHistoryBtn) {
        refreshHistoryBtn.addEventListener("click", loadHistory);
    }

    if (copyReportBtn) {
        copyReportBtn.addEventListener("click", async () => {
            const text = reportBody.textContent || "";
            if (!text) return;
            try {
                await navigator.clipboard.writeText(text);
                const label = copyReportBtn.querySelector("span");
                if (label) {
                    label.textContent = "Copied!";
                    setTimeout(() => {
                        label.textContent = "Copy";
                    }, 1500);
                }
            } catch {
                showFeedback("error", "Unable to copy to clipboard.");
            }
        });
    }

    if (downloadPdfBtn) {
        downloadPdfBtn.addEventListener("click", async () => {
            if (!currentReport) return;

            const label = downloadPdfBtn.querySelector("span");
            downloadPdfBtn.disabled = true;
            if (label) label.textContent = "Generating PDF...";

            try {
                let response;
                if (currentReport.id) {
                    response = await fetch(`${API_BASE}/api/history/${currentReport.id}/pdf`);
                } else {
                    response = await fetch(`${API_BASE}/api/report/pdf`, {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify(currentReport),
                    });
                }

                if (!response.ok) {
                    showFeedback("error", "Failed to generate PDF report.");
                    return;
                }

                const blob = await response.blob();
                if (blob.size === 0) {
                    showFeedback("error", "Generated PDF was empty. Please try again.");
                    return;
                }
                const url = window.URL.createObjectURL(blob);
                const link = document.createElement("a");
                link.href = url;
                const slug = (currentReport.topic || "report")
                    .toLowerCase()
                    .replace(/[^a-z0-9]+/g, "_")
                    .replace(/^_|_$/g, "")
                    .slice(0, 40);
                link.download = `researchmate_${slug || "report"}.pdf`;
                document.body.appendChild(link);
                link.click();
                link.remove();
                window.URL.revokeObjectURL(url);
            } catch {
                showFeedback("error", "Unable to download PDF right now.");
            } finally {
                downloadPdfBtn.disabled = false;
                if (label) label.textContent = "Download PDF";
            }
        });
    }

    if (researchForm) {
        researchForm.addEventListener("submit", async (event) => {
            event.preventDefault();

            const topic = topicInput.value.trim();
            if (!topic) {
                showFeedback("error", "Please enter a research topic before starting.");
                topicInput.focus();
                return;
            }

            setLoading(true);
            showFeedback("loading", "Running 5-agent LangGraph research workflow...");

            try {
                const response = await fetch(`${API_BASE}/api/research/stream`, {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                    },
                    body: JSON.stringify({
                        topic,
                        depth: selectedDepth,
                    }),
                });

                if (!response.ok) {
                    const errResult = await response.json();
                    showFeedback("error", errResult.error || "Something went wrong. Please try again.");
                    return;
                }

                const reader = response.body.getReader();
                const decoder = new TextDecoder();
                let buffer = "";

                while (true) {
                    const { value, done } = await reader.read();
                    if (done) break;

                    buffer += decoder.decode(value, { stream: true });
                    const lines = buffer.split("\n");
                    buffer = lines.pop() || "";

                    for (const line of lines) {
                        if (!line.trim()) continue;
                        const eventData = JSON.parse(line);

                        if (eventData.agent_statuses) {
                            updateAgentStatuses(eventData.agent_statuses);
                        }

                        if (eventData.type === "error") {
                            showFeedback("error", eventData.error || "Agent workflow failed.");
                            return;
                        }

                        if (eventData.type === "completed") {
                            if (eventData.data && eventData.data.agent_statuses) {
                                updateAgentStatuses(eventData.data.agent_statuses);
                            }
                            const statusMsg = eventData.data.db_saved
                                ? eventData.message
                                : `${eventData.message} (Note: ${eventData.data.db_error || "not saved to DB"})`;
                            showFeedback("success", statusMsg);
                            displayReport(eventData.data);
                            if (eventData.data.db_saved) {
                                await loadHistory();
                            }
                        }
                    }
                }
            } catch (err) {
                showFeedback("error", "Unable to reach the server. Please check that Flask is running.");
            } finally {
                setLoading(false);
            }
        });
    }

    // Load saved research history on startup
    loadHistory();
});
