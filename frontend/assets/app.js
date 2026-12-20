(function () {
  "use strict";

  let universe = null;
  let activePresetId = "rates75";

  function renderExecution(question, exec) {
    document.getElementById("q-title").textContent = `Query: ${question}`;
    document.getElementById("sql-block").textContent = exec.sql;
    document.getElementById("lat-stat").textContent = `${exec.latency_ms}ms`;

    const ban = document.getElementById("answer-banner");
    const tag = document.getElementById("exec-tag");
    if (!exec.allowed) {
      ban.textContent = `GUARDRAIL BLOCKED (HTTP 400): ${exec.blocked_reason}`;
      ban.className = "answer-banner blocked";
      tag.textContent = "BLOCKED · HTTP 400";
      tag.className = "tag tag-red mono";
    } else {
      ban.textContent = `Read-only SQL validated & executed deterministically (${exec.row_count} row${exec.row_count === 1 ? "" : "s"} returned in ${exec.latency_ms}ms).`;
      ban.className = "answer-banner";
      tag.textContent = `SQL PASS · ${exec.latency_ms}ms`;
      tag.className = "tag tag-green mono";
    }

    document.getElementById("res-thead").innerHTML =
      `<tr>${exec.columns.map((c, i) => `<th class="${i > 1 ? "num" : ""}">${c}</th>`).join("")}</tr>`;
    document.getElementById("res-tbody").innerHTML = exec.rows
      .map(
        (r) =>
          `<tr>${r.map((cell, i) => `<td class="${i > 1 ? "num " : ""}mono">${cell}</td>`).join("")}</tr>`
      )
      .join("");
  }

  function renderAll() {
    if (!universe) return;
    const chips = document.getElementById("chips");
    chips.innerHTML = "";
    universe.presets.forEach((p) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "chip" + (p.id === activePresetId ? " active" : "") + (p.is_adversarial ? " danger" : "");
      b.textContent = p.label;
      b.addEventListener("click", () => {
        activePresetId = p.id;
        renderAll();
      });
      chips.appendChild(b);
    });

    const p = universe.presets.find((x) => x.id === activePresetId) || universe.presets[0];
    renderExecution(p.question, p.execution);

    document.getElementById("ledger-preview").innerHTML = universe.positions
      .map(
        (pos) => `
        <tr>
          <td class="mono"><strong>${pos.ticker}</strong></td>
          <td>${pos.sector}</td>
          <td class="num mono">$${pos.market_value_m.toFixed(1)}</td>
          <td class="num mono">${pos.equity_beta.toFixed(2)}</td>
          <td class="num mono">${pos.dv01_k !== 0 ? `$${pos.dv01_k.toFixed(1)}` : "$0.0"}</td>
        </tr>
      `
      )
      .join("");

    document.getElementById("limits-tbody").innerHTML = universe.risk_limits
      .map(
        (l) => `
        <tr>
          <td class="mono"><strong>${l.rule_id}</strong></td>
          <td>${l.description}</td>
          <td class="num mono">${l.limit_pct.toFixed(1)}%</td>
        </tr>
      `
      )
      .join("");

    if (universe.evals) {
      document.getElementById("evals-tbody").innerHTML = universe.evals.results
        .map(
          (r) => `
          <tr>
            <td class="mono">${r.id}</td>
            <td>${r.category}</td>
            <td><span class="tag ${r.passed ? "tag-green" : "tag-red"} mono">${r.passed ? "PASS" : "FAIL"}</span></td>
            <td class="mono">${r.detail}</td>
          </tr>
        `
        )
        .join("");
    }
  }

  function wireControls() {
    document.querySelectorAll(".wb-tab").forEach((tab) => {
      tab.addEventListener("click", () => {
        document.querySelectorAll(".wb-tab").forEach((t) => t.classList.remove("active"));
        document.querySelectorAll(".wb-panel").forEach((p) => p.classList.remove("active"));
        tab.classList.add("active");
        document.getElementById(`wb-${tab.dataset.wb}`).classList.add("active");
      });
    });

    document.getElementById("nl-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const q = document.getElementById("nl-input").value.trim();
      const code = document.getElementById("nl-code").value.trim();
      const status = document.getElementById("nl-status");
      if (!q || !code) return;

      status.textContent = "Translating natural language to validated read-only SQL...";
      try {
        const res = await fetch("/api/query", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ question: q, access_code: code }),
        });
        const data = await res.json();
        if (!res.ok) {
          status.textContent = data.detail || "Unable to run query.";
          return;
        }
        renderExecution(data.question, data.execution);
        const rem = data.quota ? data.quota.user_remaining : 0;
        status.textContent = `Custom query executed (${rem} queries remaining for this visitor).`;
      } catch (_err) {
        status.textContent =
          "Live custom NL-to-SQL requires the local API service. All 5 preset PM queries and the SQLi guardrail demo work live above.";
      }
    });
  }

  async function init() {
    wireControls();
    try {
      const resp = await fetch("data/universe.json");
      if (!resp.ok) throw new Error("Missing snapshot");
      universe = await resp.json();
    } catch (_e) {
      const resp = await fetch("/api/universe");
      universe = await resp.json();
    }
    renderAll();
  }

  init();
})();
