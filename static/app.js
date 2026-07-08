const $ = (s) => document.querySelector(s);
const msg = $("#msg"), go = $("#go"), status = $("#status"), errBox = $("#error");
const pipeline = $("#pipeline"), verdict = $("#verdict");
const steps = [...document.querySelectorAll(".step")];

document.querySelectorAll(".sample").forEach((b) =>
  b.addEventListener("click", () => { msg.value = b.dataset.msg; msg.focus(); }));

function resetUI() {
  errBox.hidden = true;
  verdict.hidden = true;
  pipeline.hidden = false;
  steps.forEach((s) => { s.classList.remove("on", "done", "running"); s.querySelector(".out").textContent = ""; });
}

let ticker = null;
function startTicker() {
  // The API returns all steps at once; animate the "running" state through
  // the pipeline while we wait so progress is visible.
  let i = 0;
  steps[0].classList.add("on", "running");
  ticker = setInterval(() => {
    if (i < steps.length - 1) {
      steps[i].classList.remove("running");
      i += 1;
      steps[i].classList.add("on", "running");
    }
  }, 9000);
}
function stopTicker() { clearInterval(ticker); ticker = null; }

async function run() {
  const message = msg.value.trim();
  if (!message) { showError("Please enter a customer message."); return; }
  resetUI();
  go.disabled = true;
  status.textContent = "Running 4 agents… (typically 20–60 s)";
  startTicker();
  try {
    const r = await fetch("/api/resolve", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });
    const data = await r.json();
    stopTicker();
    if (!r.ok) { showError(data.error || "Something went wrong."); return; }
    reveal(data);
  } catch (e) {
    stopTicker();
    showError("Could not reach the server. Is run.py still running?");
  } finally {
    go.disabled = false;
    status.textContent = "";
  }
}

function reveal(data) {
  data.steps.forEach((st, i) => {
    setTimeout(() => {
      const el = steps[i];
      el.classList.remove("running");
      el.classList.add("on", "done");
      el.querySelector(".out").textContent = st.output;
      if (i === data.steps.length - 1) showVerdict(data);
    }, i * 420);
  });
}

function showVerdict(data) {
  const d = $("#decision");
  d.textContent = data.decision === "ESCALATE" ? "⚠ ESCALATE" : "✔ AUTO_RESOLVE";
  d.className = "decision " + (data.decision === "ESCALATE" ? "esc" : "auto");
  $("#rule").textContent = "rule: " + data.rule_fired;
  $("#route").textContent = "route: " + data.route;
  $("#priority").textContent = "priority: " + data.priority;
  $("#latency").textContent = (data.latency_ms / 1000).toFixed(1) + " s · " + data.model;
  $("#final").textContent = data.final;
  $("#logentry").textContent = JSON.stringify(data.log_entry, null, 2);
  verdict.hidden = false;
  verdict.scrollIntoView({ behavior: "smooth", block: "start" });
}

function showError(text) {
  stopTicker();
  steps.forEach((s) => s.classList.remove("running"));
  errBox.textContent = text;
  errBox.hidden = false;
}

go.addEventListener("click", run);
msg.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.ctrlKey) run(); });
