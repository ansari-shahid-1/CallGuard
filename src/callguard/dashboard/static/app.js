(function () {
  "use strict";

  const PAGE_SIZE = 10;
  let historyOffset = 0;
  let historyTotal = 0;
  const byId = (id) => document.getElementById(id);
  const form = byId("audit-form");
  const callIdInput = byId("call-id");
  const transcriptInput = byId("transcript-input");
  const submitButton = byId("submit-button");
  const submitMessage = byId("submit-message");
  const resultContent = byId("result-content");
  const historyList = byId("history-list");
  const historyMessage = byId("history-message");

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = String(text);
    return node;
  }

  function showMessage(target, message, kind) {
    target.textContent = message || "";
    target.className = "message" + (kind ? " " + kind : "");
  }

  async function requestJson(url, options) {
    const response = await fetch(url, options);
    let body;
    try { body = await response.json(); } catch (_) { body = null; }
    if (!response.ok) {
      const detail = body && body.message ? body.message : "The API returned HTTP " + response.status + ".";
      const fields = body && Array.isArray(body.details)
        ? body.details.map((item) => [item.field, item.message].filter(Boolean).join(": ")).join("; ")
        : "";
      throw new Error(fields ? detail + " " + fields : detail);
    }
    return body;
  }

  function verdictPresentation(status, verdict) {
    if (status !== "COMPLETED") {
      return { label: verdict || "Verdict unavailable", className: "incomplete" };
    }
    if (verdict === "SAFE") return { label: "SAFE", className: "safe" };
    if (verdict === "VIOLATION") return { label: "VIOLATION", className: "violation" };
    if (verdict === "NEEDS_REVIEW") return { label: "NEEDS_REVIEW", className: "review" };
    return { label: "Verdict unavailable", className: "incomplete" };
  }

  function dateText(value) {
    if (!value) return "Unavailable";
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
  }

  function addDetail(parent, label, value) {
    const row = element("div", "detail-row");
    row.append(element("dt", "", label), element("dd", "", value || "Unavailable"));
    parent.appendChild(row);
  }

  function renderEvidence(parent, evidence) {
    const section = element("section", "result-section");
    section.appendChild(element("h3", "", "Evidence"));
    if (!evidence.length) {
      section.appendChild(element("p", "muted", "No evidence quotes were returned."));
    } else {
      evidence.forEach((item) => {
        const card = element("article", "evidence-card");
        const meta = [item.policy_id, "Turn " + item.turn_number, item.speaker].filter(Boolean).join(" · ");
        card.appendChild(element("div", "evidence-meta", meta));
        // The API's safe projection replaces verbatim_quote with redacted_quote.
        card.appendChild(element("blockquote", "", item.redacted_quote || "[No redacted quote returned]"));
        if (item.reason) card.appendChild(element("p", "evidence-reason", item.reason));
        if (item.severity || item.confidence !== undefined) {
          card.appendChild(element("p", "evidence-reason", [item.severity && "Severity: " + item.severity, item.confidence !== undefined && "Confidence: " + item.confidence].filter(Boolean).join(" · ")));
        }
        section.appendChild(card);
      });
    }
    parent.appendChild(section);
  }

  function renderAudit(record) {
    resultContent.replaceChildren();
    const decision = record.decision || {};
    const processing = record.processing_status || decision.processing_status || "Unavailable";
    const verdict = record.verdict === undefined ? decision.verdict : record.verdict;
    const presentation = verdictPresentation(processing, verdict);
    const header = element("div", "result-banner " + presentation.className);
    header.append(element("span", "status-label", processing), element("span", "verdict-label", presentation.label));
    resultContent.appendChild(header);

    const details = element("dl", "details-grid");
    addDetail(details, "Audit ID", record.audit_id || decision.audit_id);
    addDetail(details, "Call ID", record.call_id || decision.call_id);
    addDetail(details, "Created", dateText(record.created_at || decision.created_at));
    addDetail(details, "Completed", dateText(record.completed_at));
    const policyIds = new Set([...(decision.violated_policy_ids || []), ...(decision.review_policy_ids || [])]);
    (decision.evidence || []).forEach((item) => item.policy_id && policyIds.add(item.policy_id));
    (decision.detector_results || []).forEach((item) => item.policy_id && policyIds.add(item.policy_id));
    addDetail(details, "Policies checked / involved", [...policyIds].sort().join(", ") || "Unavailable");
    resultContent.appendChild(details);

    if (processing !== "COMPLETED") {
      resultContent.appendChild(element("p", "incomplete-note", "Processing is " + processing + ". This audit is not presented as SAFE."));
    }
    const incomplete = decision.incomplete_checks || [];
    const failed = (decision.detector_results || []).filter((item) => item.status !== "COMPLETED");
    if (incomplete.length || failed.length) {
      const section = element("section", "result-section");
      section.appendChild(element("h3", "", "Incomplete checks and detector errors"));
      incomplete.forEach((policy) => section.appendChild(element("p", "", policy)));
      failed.forEach((item) => section.appendChild(element("p", "error-detail", [item.policy_id, item.detector_id, item.status, item.error_type, item.error_message || item.skip_reason].filter(Boolean).join(" · "))));
      resultContent.appendChild(section);
    }
    renderEvidence(resultContent, decision.evidence || []);
  }

  function renderHistory(data) {
    historyList.replaceChildren();
    historyTotal = Number(data.total) || 0;
    const items = Array.isArray(data.items) ? data.items : [];
    if (!items.length) {
      historyList.appendChild(element("p", "empty-state", historyOffset ? "No audits on this page." : "No audits have been saved yet."));
    } else {
      items.forEach((record) => {
        const decision = record.decision || {};
        const status = record.processing_status || decision.processing_status || "Unavailable";
        const verdict = record.verdict === undefined ? decision.verdict : record.verdict;
        const presentation = verdictPresentation(status, verdict);
        const row = element("article", "history-item");
        const summary = element("div", "history-summary");
        summary.append(element("strong", "", record.call_id || "Call ID unavailable"), element("span", "history-id", record.audit_id || "Audit ID unavailable"));
        const state = element("span", "pill " + presentation.className, status + " · " + presentation.label);
        const open = element("button", "button text-button", "Open details");
        open.type = "button";
        open.addEventListener("click", () => loadAudit(record.audit_id));
        row.append(summary, element("span", "history-date", dateText(record.created_at)), state, open);
        historyList.appendChild(row);
      });
    }
    const limit = Number(data.limit) || PAGE_SIZE;
    historyOffset = Number(data.offset) || 0;
    const currentPage = Math.floor(historyOffset / limit) + 1;
    byId("page-label").textContent = "Page " + currentPage + " · " + historyTotal + " audits";
    byId("previous-page").disabled = historyOffset <= 0;
    byId("next-page").disabled = historyOffset + items.length >= historyTotal || items.length === 0;
  }

  async function loadHistory() {
    showMessage(historyMessage, "Loading history…", "loading");
    historyList.replaceChildren();
    try {
      const data = await requestJson("/audits?limit=" + PAGE_SIZE + "&offset=" + historyOffset);
      showMessage(historyMessage, "", "");
      renderHistory(data);
    } catch (error) {
      historyList.appendChild(element("p", "empty-state", "Audit history is unavailable."));
      showMessage(historyMessage, error.message, "error");
      byId("previous-page").disabled = true;
      byId("next-page").disabled = true;
    }
  }

  async function loadAudit(auditId) {
    if (!auditId) return;
    resultContent.replaceChildren(element("p", "empty-state", "Loading audit details…"));
    try {
      renderAudit(await requestJson("/audits/" + encodeURIComponent(auditId)));
    } catch (error) {
      resultContent.replaceChildren(element("p", "message error", "Could not load this audit: " + error.message));
    }
  }

  async function checkHealth() {
    const dot = byId("health-dot");
    try {
      const health = await requestJson("/health");
      dot.className = "health-dot ok";
      byId("health-text").textContent = "API available · " + (health.phase || "CallGuard");
    } catch (_) {
      dot.className = "health-dot err";
      byId("health-text").textContent = "API unavailable";
    }
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (submitButton.disabled) return;
    let parsed;
    try {
      parsed = JSON.parse(transcriptInput.value);
    } catch (_) {
      showMessage(submitMessage, "Transcript must be valid JSON.", "error");
      return;
    }
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
      showMessage(submitMessage, "Transcript JSON must be an object with agent_id, language, and turns.", "error");
      return;
    }
    const callId = callIdInput.value.trim();
    if (!callId) {
      showMessage(submitMessage, "Enter a call ID.", "error");
      callIdInput.focus();
      return;
    }
    parsed.call_id = callId;
    submitButton.disabled = true;
    submitButton.textContent = "Auditing…";
    showMessage(submitMessage, "Submitting transcript and waiting for the audit…", "loading");
    try {
      const record = await requestJson("/audits", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ transcript: parsed }),
      });
      showMessage(submitMessage, record.idempotent_replay ? "Existing matching audit returned." : "Audit saved.", "success");
      renderAudit(record);
      historyOffset = 0;
      await loadHistory();
    } catch (error) {
      showMessage(submitMessage, error.message, "error");
    } finally {
      submitButton.disabled = false;
      submitButton.textContent = "Run audit";
    }
  });

  byId("sample-select").addEventListener("change", async (event) => {
    const filename = event.target.value;
    if (!filename) return;
    showMessage(submitMessage, "Loading synthetic example…", "loading");
    try {
      const response = await fetch("/synthetic/" + encodeURIComponent(filename));
      if (!response.ok) throw new Error("Could not load sample (HTTP " + response.status + ").");
      const transcript = await response.json();
      callIdInput.value = transcript.call_id || "";
      transcriptInput.value = JSON.stringify(transcript, null, 2);
      showMessage(submitMessage, "Synthetic transcript loaded. Review it, then run the audit.", "success");
    } catch (error) {
      showMessage(submitMessage, error.message, "error");
    }
  });

  byId("refresh-history").addEventListener("click", () => loadHistory());
  byId("previous-page").addEventListener("click", () => { historyOffset = Math.max(0, historyOffset - PAGE_SIZE); loadHistory(); });
  byId("next-page").addEventListener("click", () => { if (historyOffset + PAGE_SIZE < historyTotal) { historyOffset += PAGE_SIZE; loadHistory(); } });
  checkHealth();
  loadHistory();
})();
