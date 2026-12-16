(() => {
  let state = null;
  let audioCtx = null;
  let filterSlot = "";

  const api = async (path, opts = {}) => {
    const res = await fetch(path, { headers: { "Content-Type": "application/json" }, ...opts });
    if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || res.statusText);
    return res.json();
  };

  function showBanner(msg) {
    const el = document.getElementById("bannerMsg");
    if (!msg) return el.classList.add("hidden");
    el.textContent = msg;
    el.classList.remove("hidden");
  }

  function playChime() {
    if (state && state.config && !state.config.sound_enabled) return;
    try {
      audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
      if (audioCtx.state === "suspended") audioCtx.resume();
      const now = audioCtx.currentTime;
      [587.33, 880.0].forEach((freq, i) => {
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = "sine";
        osc.frequency.setValueAtTime(freq, now + i * 0.12);
        gain.gain.setValueAtTime(0.001, now + i * 0.12);
        gain.gain.exponentialRampToValueAtTime(0.14, now + i * 0.12 + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.001, now + i * 0.12 + 0.35);
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start(now + i * 0.12);
        osc.stop(now + i * 0.12 + 0.38);
      });
    } catch (_) {}
  }

  function sendDesktopNotify(title, body) {
    if (state && state.config && !state.config.desktop_notify) return;
    if (!window.isSecureContext || !("Notification" in window)) return;
    if (Notification.permission === "granted") {
      const n = new Notification(title, { body });
      n.onclick = () => window.focus();
    }
  }

  async function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return;
    }
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    document.body.removeChild(ta);
  }

  function renderAll() {
    if (!state) return;
    const rt = state.runtime || {};
    const cfg = state.config || {};
    const net = state.network || {};

    const lanBadge = document.getElementById("lanBadge");
    if (net.lan_urls && net.lan_urls.length) {
      lanBadge.textContent = `LAN: ${net.lan_urls[0]}`;
      lanBadge.classList.remove("hidden");
    } else {
      lanBadge.classList.add("hidden");
    }

    document.getElementById("scanStep").textContent = rt.scanning ? rt.current_step : (rt.timer_running ? "Timer active" : "Timer paused");
    const timerBtn = document.getElementById("timerToggleBtn");
    timerBtn.textContent = rt.timer_running ? "Pause Timer" : "Start Timer";
    timerBtn.className = rt.timer_running
      ? "rounded-lg px-3 py-1.5 text-sm font-medium bg-amber-500/20 text-amber-300 border border-amber-500/40 hover:bg-amber-500/30 transition"
      : "rounded-lg px-3 py-1.5 text-sm font-medium bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 hover:bg-emerald-500/30 transition";

    const scanBtn = document.getElementById("scanNowBtn");
    scanBtn.disabled = Boolean(rt.scanning);
    scanBtn.textContent = rt.scanning ? "Scanning..." : "Scan Now";
    document.getElementById("soundToggleBtn").textContent = `Sound: ${cfg.sound_enabled ? "On" : "Off"}`;

    window.MentorRender.renderTelemetry(state);
    window.MentorRender.renderDiagnostics(state);
    window.MentorRender.renderSlots(state);
    window.MentorRender.renderAlerts(state, filterSlot);
    window.MentorRender.renderLogs(state);
  }

  function updateCountdown() {
    const el = document.getElementById("countdownText");
    const rt = state && state.runtime;
    if (!rt || !rt.timer_running || !rt.next_scan_at) {
      el.textContent = "--:--";
      return;
    }
    const rem = Math.max(0, Math.floor(rt.next_scan_at - Date.now() / 1000));
    const mm = String(Math.floor(rem / 60)).padStart(2, "0");
    const ss = String(rem % 60).padStart(2, "0");
    el.textContent = `${mm}:${ss}`;
  }

  async function refreshState() {
    state = await api("/api/state");
    renderAll();
    updateCountdown();
  }

  async function loadPickers() {
    const data = await api("/api/characters");
    if (data.auth_error) showBanner(data.auth_error);
    const cfg = state.config || {};
    const chars = data.characters || [];
    const charEl = document.getElementById("charSelect");
    const charOpts = chars.length
      ? chars.map((c) => `<option value="${c.name}" ${cfg.character_name === c.name ? "selected" : ""}>${c.name} (Lv ${c.level} ${c.league})</option>`)
      : [`<option value="${cfg.character_name || ""}">${cfg.character_name || "Select character..."}</option>`];
    charEl.innerHTML = charOpts.join("");
    if (!cfg.character_name && chars.length) {
      const pick = chars.find((c) => c.current) || chars[0];
      await api("/api/config", { method: "PUT", body: JSON.stringify({ character_name: pick.name }) });
      await refreshState();
    }

    const leagues = data.leagues || [];
    const lgEl = document.getElementById("leagueSelect");
    const lgIds = leagues.map((l) => l.id);
    if (cfg.league && !lgIds.includes(cfg.league)) lgIds.unshift(cfg.league);
    lgEl.innerHTML = lgIds.map((id) => `<option value="${id}" ${cfg.league === id ? "selected" : ""}>${id}</option>`).join("");
  }

  function connectSSE() {
    const es = new EventSource("/api/events");
    es.addEventListener("status", (e) => { if (state) { state.runtime = JSON.parse(e.data); renderAll(); } });
    es.addEventListener("log", (e) => { if (state) { state.logs = [JSON.parse(e.data), ...(state.logs || [])].slice(0, 80); window.MentorRender.renderLogs(state); } });
    es.addEventListener("character_updated", (e) => { const rt = state && state.runtime; const net = state && state.network; state = { ...JSON.parse(e.data), runtime: rt, network: net }; renderAll(); });
    es.addEventListener("slot_updated", (e) => { const st = JSON.parse(e.data); if (state) { state.slot_status[st.slot] = st; window.MentorRender.renderSlots(state); } });
    es.addEventListener("upgrade_alert", (e) => {
      const alert = JSON.parse(e.data);
      if (state) {
        state.alerts = [alert, ...(state.alerts || [])];
        window.MentorRender.renderAlerts(state, filterSlot);
      }
      playChime();
      sendDesktopNotify(`PoE2 Upgrade: ${alert.slot} (+${Number(alert.score_pct).toFixed(1)}%)`, `${alert.name} ${alert.type_line} — ${alert.price_amount ?? "?"} ${alert.price_currency ?? ""}`);
    });
    es.addEventListener("error", (e) => { if (e.data) showBanner(JSON.parse(e.data).message); });
    es.onerror = () => { es.close(); setTimeout(connectSSE, 3000); };
  }

  function wireEvents() {
    document.getElementById("charSelect").onchange = async (e) => { await api("/api/config", { method: "PUT", body: JSON.stringify({ character_name: e.target.value }) }); await refreshState(); };
    document.getElementById("leagueSelect").onchange = async (e) => { await api("/api/config", { method: "PUT", body: JSON.stringify({ league: e.target.value }) }); await refreshState(); };
    document.getElementById("timerToggleBtn").onclick = async () => { await api(state.runtime.timer_running ? "/api/timer/pause" : "/api/timer/start", { method: "POST" }); await refreshState(); };
    document.getElementById("scanNowBtn").onclick = async () => { showBanner(""); try { await api("/api/scan", { method: "POST" }); } catch (err) { showBanner(err.message); } };
    document.getElementById("soundToggleBtn").onclick = async () => { await api("/api/config", { method: "PUT", body: JSON.stringify({ sound_enabled: !state.config.sound_enabled }) }); await refreshState(); };
    document.getElementById("notifyToggleBtn").onclick = async () => {
      if (!window.isSecureContext || !("Notification" in window)) return showBanner("Desktop Notification API requires localhost or HTTPS; browser audio chime still works on LAN.");
      const perm = await Notification.requestPermission();
      showBanner(perm === "granted" ? "" : "Browser notifications were not granted.");
    };
    document.getElementById("testPingBtn").onclick = () => { playChime(); sendDesktopNotify("PoE2 Gear Mentor", "Test upgrade ping is active!"); };
    document.getElementById("alertSlotFilter").onchange = (e) => { filterSlot = e.target.value; window.MentorRender.renderAlerts(state, filterSlot); };
    document.getElementById("clearAlertsBtn").onclick = async () => { await api("/api/alerts/clear", { method: "POST" }); await refreshState(); };

    document.getElementById("slotsBox").addEventListener("click", async (e) => {
      const scanSlot = e.target.getAttribute("data-slot-scan");
      if (scanSlot) try { await api(`/api/scan/${encodeURIComponent(scanSlot)}`, { method: "POST" }); } catch (err) { showBanner(err.message); }
    });
    document.getElementById("slotsBox").addEventListener("change", async (e) => {
      const tSlot = e.target.getAttribute("data-slot-toggle");
      const uSlot = e.target.getAttribute("data-slot-unique");
      const bSlot = e.target.getAttribute("data-slot-budget");
      if (tSlot) await api("/api/config", { method: "PUT", body: JSON.stringify({ slots: { [tSlot]: { enabled: e.target.checked } } }) });
      if (uSlot) await api("/api/config", { method: "PUT", body: JSON.stringify({ slots: { [uSlot]: { allow_replace_unique: e.target.checked } } }) });
      if (bSlot) {
        const val = e.target.value.trim() ? Number(e.target.value) : null;
        await api("/api/config", { method: "PUT", body: JSON.stringify({ slots: { [bSlot]: { max_price: val } } }) });
      }
    });

    document.getElementById("alertsBox").addEventListener("click", async (e) => {
      const cid = e.target.getAttribute("data-copy-whisper");
      const did = e.target.getAttribute("data-dismiss-alert");
      if (cid) {
        const item = (state.alerts || []).find((a) => a.item_id === cid);
        if (item && item.whisper) { await copyText(item.whisper); e.target.textContent = "Copied!"; setTimeout(() => (e.target.textContent = "Copy Whisper"), 1500); }
      }
      if (did) { await api(`/api/alerts/${encodeURIComponent(did)}/dismiss`, { method: "POST" }); await refreshState(); }
    });

    const modal = document.getElementById("settingsModal");
    document.getElementById("settingsOpenBtn").onclick = () => {
      const c = state.config;
      document.getElementById("cfgInterval").value = c.interval_minutes;
      document.getElementById("cfgPages").value = c.pages_per_slot;
      document.getElementById("cfgMaxPrice").value = c.global_max_price;
      document.getElementById("cfgCurrency").value = c.global_currency;
      document.getElementById("cfgMinGain").value = c.min_gain_pct;
      document.getElementById("cfgStatus").value = c.status;
      document.getElementById("cfgWeights").value = (c.stat_weights || []).join(", ");
      document.getElementById("cfgResGuard").value = c.guardrails.protect_capped_resists;
      document.getElementById("cfgSpiritGuard").value = c.guardrails.protect_spirit;
      document.getElementById("cfgFallback").checked = c.guardrails.auto_fallback_zero_dps;
      document.getElementById("cfgCorrupted").checked = c.include_corrupted;
      document.getElementById("cfgMirrored").checked = c.include_mirrored;
      modal.classList.remove("hidden");
    };
    document.getElementById("settingsCloseBtn").onclick = () => modal.classList.add("hidden");
    document.getElementById("settingsSaveBtn").onclick = async () => {
      const patch = {
        interval_minutes: Number(document.getElementById("cfgInterval").value) || 10,
        pages_per_slot: Number(document.getElementById("cfgPages").value) || 2,
        global_max_price: Number(document.getElementById("cfgMaxPrice").value) || 0,
        global_currency: document.getElementById("cfgCurrency").value,
        min_gain_pct: Number(document.getElementById("cfgMinGain").value) || 0,
        status: document.getElementById("cfgStatus").value,
        stat_weights: document.getElementById("cfgWeights").value.split(",").map((s) => s.trim()).filter(Boolean),
        include_corrupted: document.getElementById("cfgCorrupted").checked,
        include_mirrored: document.getElementById("cfgMirrored").checked,
        guardrails: {
          protect_capped_resists: document.getElementById("cfgResGuard").value,
          protect_spirit: document.getElementById("cfgSpiritGuard").value,
          auto_fallback_zero_dps: document.getElementById("cfgFallback").checked,
        },
      };
      await api("/api/config", { method: "PUT", body: JSON.stringify(patch) });
      modal.classList.add("hidden");
      await refreshState();
    };
  }

  (async () => {
    wireEvents();
    await refreshState();
    await loadPickers().catch((e) => showBanner(e.message));
    connectSSE();
    setInterval(updateCountdown, 1000);
  })();
})();
