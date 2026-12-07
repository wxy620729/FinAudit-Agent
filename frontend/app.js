const apiBase = "";

const occupationInput = document.getElementById("occupation");
const companyInput = document.getElementById("company");
const addressInput = document.getElementById("address");
const videoFileInput = document.getElementById("videoFile");
const fileName = document.getElementById("fileName");
const auditButton = document.getElementById("auditButton");
const progressBox = document.getElementById("progressBox");
const progressTitle = document.getElementById("progressTitle");
const progressText = document.getElementById("progressText");
const resultSection = document.getElementById("resultSection");
const errorBox = document.getElementById("errorBox");
const apiStatus = document.getElementById("apiStatus");
const downloadPdfButton = document.getElementById("downloadPdfButton");

let latestReport = null;

function showError(message) {
  errorBox.textContent = message;
  errorBox.classList.remove("hidden");
}

function clearError() {
  errorBox.classList.add("hidden");
  errorBox.textContent = "";
}

function setProgress(title, text) {
  progressTitle.textContent = title;
  progressText.textContent = text;
  progressBox.classList.remove("hidden");
}

function hideProgress() {
  progressBox.classList.add("hidden");
}

function evidenceUrl(path) {
  if (!path) return null;
  const normalized = path.replaceAll("\\", "/");
  const marker = "outputs/";
  const index = normalized.indexOf(marker);

  if (index >= 0) {
    return "/files/" + normalized.slice(index + marker.length);
  }

  return null;
}

function riskClass(level) {
  if (level === "high") return "risk-high";
  if (level === "medium") return "risk-medium";
  return "risk-low";
}

function renderCustomerFindings(report) {
  const container = document.getElementById("customerFindings");
  const findings = report.customer?.findings || [];

  if (!findings.length) {
    container.innerHTML = "<p>未发现当前规则范围内的明显风险。</p>";
    return;
  }

  container.innerHTML = findings.map((item, index) => `
    <div class="finding-item">
      <strong>风险 ${index + 1}：${item.risk_type || "客户资料风险"}</strong>
      <p>${item.message || ""}</p>
      <p><b>建议：</b>${item.suggestion || "人工复核"}</p>
      <p><b>置信度：</b>${item.confidence ?? "-"}</p>
    </div>
  `).join("");
}

function renderVideoFindings(report) {
  const container = document.getElementById("videoFindings");
  const findings = report.video?.findings || [];

  if (!findings.length) {
    container.innerHTML = "<p>未发现达到当前阈值的视频异常。</p>";
    return;
  }

  container.innerHTML = findings.map((item, index) => `
    <div class="finding-item">
      <strong>异常 ${index + 1}：${item.risk_name || item.risk_type}</strong>
      <p>${item.start_time}s ~ ${item.end_time}s，持续 ${item.duration}s</p>
      <p>${item.message || ""}</p>
    </div>
  `).join("");
}

function renderEvidence(report) {
  const gallery = document.getElementById("evidenceGallery");
  const findings = report.video?.findings || [];
  const items = findings
    .filter(item => item.evidence_image)
    .map(item => ({
      title: item.risk_name || item.risk_type,
      url: evidenceUrl(item.evidence_image),
      time: item.start_time
    }))
    .filter(item => item.url);

  if (!items.length) {
    gallery.innerHTML = "<p>暂无证据截图。</p>";
    return;
  }

  gallery.innerHTML = items.map(item => `
    <div class="evidence-card">
      <img src="${item.url}" alt="${item.title}" />
      <div>
        <strong>${item.title}</strong><br/>
        ${item.time}s 代表帧
      </div>
    </div>
  `).join("");
}

function renderList(elementId, items, emptyText) {
  const element = document.getElementById(elementId);
  if (!items?.length) {
    element.innerHTML = `<li>${emptyText}</li>`;
    return;
  }
  element.innerHTML = items.map(item => `<li>${item}</li>`).join("");
}

function renderReport(payload) {
  const report = payload.report;
  latestReport = payload;

  document.getElementById("decisionText").textContent =
    report.audit_conclusion?.decision_cn || "-";

  const riskBadge = document.getElementById("riskBadge");
  riskBadge.textContent =
    report.audit_conclusion?.risk_level_cn || "-";
  riskBadge.className =
    "risk-badge " + riskClass(report.audit_conclusion?.risk_level);

  document.getElementById("reportId").textContent =
    payload.report_id || "-";

  renderCustomerFindings(report);
  renderVideoFindings(report);
  renderEvidence(report);
  renderList(
    "pendingReasons",
    report.pending_reasons,
    "无待进一步核验事项。"
  );
  renderList(
    "recommendations",
    report.recommendations,
    "当前未生成额外建议。"
  );

  if (payload.report_id) {
    downloadPdfButton.href =
      `/report/case/${payload.report_id}/pdf`;
    downloadPdfButton.classList.remove("hidden");
  } else {
    downloadPdfButton.classList.add("hidden");
  }

  resultSection.classList.remove("hidden");
  resultSection.scrollIntoView({ behavior: "smooth", block: "start" });
}

async function checkHealth() {
  try {
    const response = await fetch(apiBase + "/health");
    if (!response.ok) throw new Error();
    apiStatus.textContent = "后端已连接";
    apiStatus.classList.add("ok");
  } catch {
    apiStatus.textContent = "后端未连接";
    apiStatus.classList.add("bad");
  }
}

videoFileInput.addEventListener("change", () => {
  const file = videoFileInput.files?.[0];
  fileName.textContent = file ? file.name : "选择业务办理视频";
});

auditButton.addEventListener("click", async () => {
  clearError();
  resultSection.classList.add("hidden");
  downloadPdfButton.classList.add("hidden");

  const occupation = occupationInput.value.trim();
  const company = companyInput.value.trim();
  const address = addressInput.value.trim();
  const file = videoFileInput.files?.[0];

  if (!occupation || !company || !address) {
    showError("请完整填写职业、单位和地址。");
    return;
  }

  if (!file) {
    showError("请选择一个业务办理视频。");
    return;
  }

  auditButton.disabled = true;

  try {
    setProgress(
      "第一步：视频审核",
      "正在上传视频并识别异常事件..."
    );

    const formData = new FormData();
    formData.append("file", file);

    const videoResponse = await fetch(
      apiBase + "/audit/video",
      {
        method: "POST",
        body: formData
      }
    );

    if (!videoResponse.ok) {
      const text = await videoResponse.text();
      throw new Error("视频审核失败：" + text);
    }

    const videoResult = await videoResponse.json();
    const taskId = videoResult.task_id;

    if (!taskId) {
      throw new Error("视频审核成功，但未返回 task_id。");
    }

    setProgress(
      "第二步：整单审核与报告生成",
      "正在融合客户资料风险与视频异常证据..."
    );

    const reportResponse = await fetch(
      apiBase + "/report/case",
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          occupation,
          company,
          address,
          video_task_id: taskId
        })
      }
    );

    if (!reportResponse.ok) {
      const text = await reportResponse.text();
      throw new Error("整单报告生成失败：" + text);
    }

    const reportPayload = await reportResponse.json();

    setProgress(
      "审核完成",
      "正在展示审核结果..."
    );

    renderReport(reportPayload);
  } catch (error) {
    showError(error.message || String(error));
  } finally {
    hideProgress();
    auditButton.disabled = false;
  }
});

document
  .getElementById("copyReportButton")
  .addEventListener("click", async () => {
    if (!latestReport) return;

    const report = latestReport.report;

    const text = [
      "证券业务智能审核报告",
      `审核结论：${report.audit_conclusion?.decision_cn || "-"}`,
      `综合风险：${report.audit_conclusion?.risk_level_cn || "-"}`,
      `客户风险数：${report.customer?.risk_count ?? 0}`,
      `视频异常数：${report.video?.event_count ?? 0}`,
      "",
      "系统建议：",
      ...(report.recommendations || []).map(item => `- ${item}`)
    ].join("\n");

    await navigator.clipboard.writeText(text);
    alert("报告摘要已复制。");
  });

checkHealth();
