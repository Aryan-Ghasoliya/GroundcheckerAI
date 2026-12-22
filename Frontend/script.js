const scenarioSelect = document.getElementById("scenarioSelect");
const answerText = document.getElementById("answerText");
const verifyButton = document.getElementById("verifyButton");
const claimsList = document.getElementById("claimsList");
const factsList = document.getElementById("factsList");
const toast = document.getElementById("toast");

let demoData = null;
let activeScenario = null;

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("show");
  window.setTimeout(() => toast.classList.remove("show"), 2600);
}

function updateWordCount() {
  const words = answerText.value.trim() ? answerText.value.trim().split(/\s+/).length : 0;
  document.getElementById("wordCount").textContent = `${words} words`;
}

function verdictClass(verdict) {
  return String(verdict || "").toLowerCase();
}

function renderScenario(scenario) {
  activeScenario = scenario;
  answerText.value = scenario.answer;
  document.getElementById("documentName").textContent = demoData.document.name;
  document.getElementById("documentMeta").textContent =
    `Reference document · ${demoData.document.pages} pages · ${demoData.document.description}`;
  updateWordCount();
  clearReport();
  document.getElementById("reportStatus").textContent = "READY TO RUN";
}

function clearReport() {
  document.getElementById("metricTotal").textContent = "—";
  document.getElementById("metricSupported").textContent = "—";
  document.getElementById("metricPartial").textContent = "—";
  document.getElementById("metricUnsupported").textContent = "—";
  claimsList.className = "empty-state";
  claimsList.textContent = "Run verification to view claim-level results.";
  factsList.className = "empty-state";
  factsList.textContent = "Required-fact checks will appear here.";
}

function renderClaims(claims) {
  if (!claims || claims.length === 0) {
    claimsList.className = "empty-state";
    claimsList.textContent = "No claims are included in this scenario.";
    return;
  }

  claimsList.className = "";
  claimsList.innerHTML = claims.map((item, index) => {
    const evidenceHtml = (item.evidence || []).map(ev => `
      <div class="evidence">
        <blockquote>“${escapeHtml(ev.quote)}”</blockquote>
        <div class="evidence-meta">${escapeHtml(ev.source)} · Page ${escapeHtml(ev.page)} · Chunk ${escapeHtml(ev.chunk_id)}</div>
      </div>
    `).join("");

    return `
      <article class="claim-card">
        <div class="claim-top">
          <p class="claim-text"><strong>Claim ${index + 1}.</strong> ${escapeHtml(item.claim)}</p>
          <span class="verdict ${verdictClass(item.verdict)}">${escapeHtml(item.verdict.replaceAll("_", " "))}</span>
        </div>
        <p class="reasoning">${escapeHtml(item.reasoning || "")}</p>
        ${evidenceHtml || '<p class="reasoning">No validated evidence quotation is available for this claim.</p>'}
      </article>
    `;
  }).join("");
}

function renderFacts(facts) {
  if (!facts || facts.length === 0) {
    factsList.className = "empty-state";
    factsList.textContent = "No required facts were configured for this test.";
    return;
  }
  factsList.className = "";
  factsList.innerHTML = facts.map(item => `
    <div class="fact-row">
      <div>
        <p>${escapeHtml(item.fact)}</p>
        <p class="reasoning">${escapeHtml(item.reasoning || "")}</p>
      </div>
      <span class="fact-status ${verdictClass(item.status)}">${escapeHtml(item.status.replaceAll("_", " "))}</span>
    </div>
  `).join("");
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, char => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;"
  })[char]);
}

function runVerification() {
  if (!activeScenario) {
    showToast("Please select a test scenario first.");
    return;
  }

  // This is a static demo: the selected scenario supplies the precomputed results.
  const claims = activeScenario.claims || [];
  const counts = {
    supported: claims.filter(c => c.verdict === "SUPPORTED").length,
    partial: claims.filter(c => c.verdict === "PARTIALLY_SUPPORTED" || c.verdict === "CONTRADICTED").length,
    unsupported: claims.filter(c => c.verdict === "UNSUPPORTED").length
  };

  document.getElementById("metricTotal").textContent = claims.length;
  document.getElementById("metricSupported").textContent = counts.supported;
  document.getElementById("metricPartial").textContent = counts.partial;
  document.getElementById("metricUnsupported").textContent = counts.unsupported;

  renderClaims(claims);
  renderFacts(activeScenario.required_facts || []);
  document.getElementById("reportStatus").textContent = "DEMO REPORT GENERATED";
  showToast("Sample verification report loaded.");
  document.getElementById("resultsSection").scrollIntoView({ behavior: "smooth", block: "start" });
}

async function initialize() {
  try {
    const response = await fetch("demo-data.json");
    if (!response.ok) throw new Error(`Could not load demo-data.json (${response.status})`);
    demoData = await response.json();

    demoData.scenarios.forEach(scenario => {
      const option = document.createElement("option");
      option.value = scenario.id;
      option.textContent = scenario.name;
      scenarioSelect.appendChild(option);
    });

    const initial = demoData.scenarios[0];
    scenarioSelect.value = initial.id;
    renderScenario(initial);
  } catch (error) {
    console.error(error);
    claimsList.textContent = "Could not load demo-data.json. Start a local web server and open http://localhost:8000.";
    claimsList.className = "empty-state";
    showToast("Could not load sample data. Check the setup instructions.");
  }
}

scenarioSelect.addEventListener("change", () => {
  const selected = demoData.scenarios.find(item => item.id === scenarioSelect.value);
  if (selected) renderScenario(selected);
});
answerText.addEventListener("input", updateWordCount);
verifyButton.addEventListener("click", runVerification);
document.getElementById("navEvidence").addEventListener("click", () => {
  document.getElementById("claimsList").scrollIntoView({ behavior: "smooth", block: "center" });
  showToast("Evidence is displayed under each verified claim.");
});

initialize();
