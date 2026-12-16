window.MentorRender = (() => {
  const esc = (v) =>
    String(v ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");

  function fmtPrice(a) {
    if (a.price_amount == null || !a.price_currency) return "Unpriced";
    const amt = Number.isInteger(a.price_amount) ? a.price_amount : Number(a.price_amount).toFixed(2);
    const base = `${amt} ${a.price_currency}`;
    return a.price_divines != null && a.price_currency !== "divine"
      ? `${base} (${Number(a.price_divines).toFixed(2)}d)`
      : base;
  }

  function renderTelemetry(state) {
    const box = document.getElementById("telemetryBox");
    const upd = document.getElementById("charUpdated");
    const c = state.character_summary;
    if (!c) {
      box.innerHTML = `<div class="col-span-4 text-neutral-500 py-2">Select a character and run a scan to inspect build metrics.</div>`;
      upd.textContent = "";
      return;
    }
    upd.textContent = `Lv ${c.level} ${c.ascendancy || c.class}`;
    const off = c.offence || {};
    const def = c.defence || {};
    const metrics = [
      ["Combined DPS", Math.round(off.CombinedDPS || 0).toLocaleString(), "text-indigo-300"],
      ["Total EHP", Math.round(def.TotalEHP || 0).toLocaleString(), "text-emerald-300"],
      ["Life / ES", `${Math.round(def.Life || 0)} / ${Math.round(def.EnergyShield || 0)}`, "text-neutral-100"],
      ["Spirit Free", `${Math.round(def.SpiritUnreserved || 0)} / ${Math.round(def.Spirit || 0)}`, (def.SpiritUnreserved || 0) < 0 ? "text-rose-400" : "text-neutral-100"],
      ["Fire Res", `${Math.round(def.FireResist || 0)}%`, (def.FireResist || 0) < 75 ? "text-amber-300" : "text-emerald-300"],
      ["Cold Res", `${Math.round(def.ColdResist || 0)}%`, (def.ColdResist || 0) < 75 ? "text-amber-300" : "text-emerald-300"],
      ["Light Res", `${Math.round(def.LightningResist || 0)}%`, (def.LightningResist || 0) < 75 ? "text-amber-300" : "text-emerald-300"],
      ["Chaos Res", `${Math.round(def.ChaosResist || 0)}%`, (def.ChaosResist || 0) < 0 ? "text-amber-300" : "text-neutral-100"],
    ];
    box.innerHTML = metrics
      .map(([k, v, cls]) => `<div class="bg-neutral-950 border border-neutral-800 rounded-xl p-2"><div class="text-[11px] text-neutral-500">${esc(k)}</div><div class="font-mono tabular-nums text-sm font-semibold ${cls}">${esc(v)}</div></div>`)
      .join("");
  }

  function renderDiagnostics(state) {
    const box = document.getElementById("diagnosticsBox");
    const count = document.getElementById("diagCount");
    const items = state.diagnostics || [];
    count.textContent = `${items.length} notice${items.length === 1 ? "" : "s"}`;
    if (!items.length) {
      box.innerHTML = `<div class="md:col-span-2 text-xs text-emerald-400/90 bg-emerald-500/5 border border-emerald-500/20 rounded-xl px-3 py-2">No build warnings detected.</div>`;
    } else {
      const palette = {
        error: "border-rose-500/40 bg-rose-500/10 text-rose-200",
        warn: "border-amber-500/40 bg-amber-500/10 text-amber-200",
        info: "border-indigo-500/30 bg-indigo-500/10 text-indigo-200",
      };
      box.innerHTML = items
        .map((d) => `<div class="rounded-xl border px-3 py-2 text-xs ${palette[d.severity] || palette.info}"><div class="font-semibold">${esc(d.title)}</div><div class="opacity-85 mt-0.5">${esc(d.detail)}</div></div>`)
        .join("");
    }
    const histBox = document.getElementById("historyBox");
    const hist = state.history || [];
    if (!hist.length) {
      histBox.classList.add("hidden");
    } else {
      histBox.classList.remove("hidden");
      histBox.innerHTML = `<span class="text-neutral-300 font-medium">Latest Change:</span> ${esc(hist[0].summary)}`;
    }
  }

  function renderSlots(state) {
    const box = document.getElementById("slotsBox");
    const slots = (state.config && state.config.slots) || {};
    const statuses = state.slot_status || {};
    box.innerHTML = Object.keys(slots)
      .map((slot) => {
        const cfg = slots[slot] || {};
        const st = statuses[slot] || {};
        const uniqueBadge = st.is_unique ? `<span class="text-[10px] px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/30">UNIQUE</span>` : "";
        const bestTxt = st.best_score_pct != null ? `<span class="font-mono text-xs ${st.best_score_pct >= 0 ? "text-emerald-400" : "text-neutral-400"}">${st.best_score_pct >= 0 ? "+" : ""}${Number(st.best_score_pct).toFixed(1)}%</span>` : "";
        const tradeBtn = st.trade_url ? `<a href="${esc(st.trade_url)}" target="_blank" rel="noopener" class="rounded-lg px-2 py-1 text-[11px] border border-neutral-800 hover:border-indigo-500 text-neutral-300">Trade</a>` : "";
        const unlockBtn = st.is_unique
          ? `<label class="flex items-center gap-1 text-[11px] text-neutral-400"><input data-slot-unique="${esc(slot)}" type="checkbox" ${cfg.allow_replace_unique ? "checked" : ""} />Replace</label>`
          : "";
        return `
          <div class="bg-neutral-950 border border-neutral-800 rounded-xl p-2.5 flex items-center justify-between gap-2">
            <div class="min-w-0 flex-1">
              <div class="flex items-center gap-2">
                <input data-slot-toggle="${esc(slot)}" type="checkbox" ${cfg.enabled ? "checked" : ""} class="rounded" />
                <span class="text-xs font-semibold text-neutral-200">${esc(slot)}</span>
                ${uniqueBadge}
                ${bestTxt}
              </div>
              <div class="text-[11px] text-neutral-400 truncate mt-0.5">${esc(st.equipped_name || st.skipped_reason || "Empty slot")}</div>
            </div>
            <div class="flex items-center gap-1.5 shrink-0">
              ${unlockBtn}
              <input data-slot-budget="${esc(slot)}" type="number" min="0" step="1" placeholder="Max" value="${cfg.max_price ?? ""}" class="w-14 bg-neutral-900 border border-neutral-800 rounded-lg px-1.5 py-1 text-xs font-mono text-right" />
              <button data-slot-scan="${esc(slot)}" class="rounded-lg px-2 py-1 text-[11px] bg-neutral-800 hover:bg-indigo-500 hover:text-white transition">Scan</button>
              ${tradeBtn}
            </div>
          </div>`;
      })
      .join("");
  }

  function renderAlerts(state, filterSlot) {
    const box = document.getElementById("alertsBox");
    const countEl = document.getElementById("alertCount");
    const filterEl = document.getElementById("alertSlotFilter");
    const allAlerts = state.alerts || [];
    const slotSet = [...new Set(allAlerts.map((a) => a.slot))];
    filterEl.innerHTML = [`<option value="">All Slots</option>`, ...slotSet.map((s) => `<option value="${esc(s)}" ${filterSlot === s ? "selected" : ""}>${esc(s)}</option>`)].join("");

    const filtered = filterSlot ? allAlerts.filter((a) => a.slot === filterSlot) : allAlerts;
    countEl.textContent = String(filtered.length);
    if (!filtered.length) {
      box.innerHTML = `<div class="rounded-xl border border-neutral-800 bg-neutral-950 p-6 text-center text-sm text-neutral-500">No upgrade alerts yet. Start the timer or scan a slot.</div>`;
      return;
    }
    box.innerHTML = filtered
      .map((a) => {
        const title = `${a.name} ${a.type_line}`.trim();
        const warns = (a.warnings || []).map((w) => `<span class="text-[11px] px-2 py-0.5 rounded-lg bg-amber-500/15 border border-amber-500/30 text-amber-200">${esc(w)}</span>`).join(" ");
        return `
          <div class="bg-neutral-950 border border-neutral-800 rounded-xl p-3 space-y-2">
            <div class="flex flex-wrap items-start justify-between gap-2">
              <div>
                <div class="flex items-center gap-2 flex-wrap">
                  <span class="text-[11px] font-medium px-2 py-0.5 rounded-lg bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">${esc(a.slot)}</span>
                  <span class="text-sm font-semibold text-neutral-100">${esc(title)}</span>
                  <span class="font-mono text-xs text-neutral-300">${esc(fmtPrice(a))}</span>
                </div>
                <div class="flex flex-wrap gap-3 mt-1 font-mono tabular-nums text-xs">
                  <span class="text-emerald-400 font-semibold">+${Number(a.score_pct).toFixed(1)}% Score</span>
                  <span class="text-neutral-300">${a.delta_dps_pct >= 0 ? "+" : ""}${Number(a.delta_dps_pct).toFixed(1)}% DPS</span>
                  <span class="text-neutral-300">${a.delta_ehp_pct >= 0 ? "+" : ""}${Number(a.delta_ehp_pct).toFixed(1)}% EHP</span>
                  ${a.score_per_divine != null ? `<span class="text-indigo-300">${Number(a.score_per_divine).toFixed(1)} Score/Div</span>` : ""}
                </div>
              </div>
              <div class="flex items-center gap-1.5">
                <button data-copy-whisper="${esc(a.item_id)}" class="rounded-lg px-2.5 py-1 text-xs font-medium bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 hover:bg-emerald-500/30">Copy Whisper</button>
                <a href="${esc(a.trade_url)}" target="_blank" rel="noopener" class="rounded-lg px-2.5 py-1 text-xs border border-neutral-800 text-neutral-300 hover:border-indigo-500">Trade</a>
                <button data-dismiss-alert="${esc(a.item_id)}" class="rounded-lg px-2 py-1 text-xs border border-neutral-800 text-neutral-400 hover:text-rose-300">Dismiss</button>
              </div>
            </div>
            ${warns ? `<div class="flex flex-wrap gap-1.5">${warns}</div>` : ""}
            <details class="text-xs text-neutral-400">
              <summary class="cursor-pointer hover:text-neutral-200">Inspect Item Mods</summary>
              <pre class="mt-1.5 p-2 rounded-lg bg-neutral-900 border border-neutral-800 font-mono text-[11px] whitespace-pre-wrap text-neutral-300">${esc(a.item_string)}</pre>
            </details>
          </div>`;
      })
      .join("");
  }

  function renderLogs(state) {
    const box = document.getElementById("logsBox");
    const cls = { error: "text-rose-400", warn: "text-amber-300", success: "text-emerald-400", info: "text-neutral-400" };
    box.innerHTML = (state.logs || [])
      .map((l) => `<div class="${cls[l.level] || cls.info}">[${esc(String(l.timestamp).slice(11, 19))}] ${esc(l.message)}</div>`)
      .join("");
  }

  return { renderTelemetry, renderDiagnostics, renderSlots, renderAlerts, renderLogs };
})();
