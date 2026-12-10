UI_APP_JS = r"""
const MAX_FILE = 25 * 1024 * 1024;
const TAB_ICONS = { chat: "sliders", story: "book", cards: "card", memory: "bookmark", model: "cpu", learn: "learn", debug: "tool" };
const TAB_NAMES = { chat: "Chat", story: "Story", cards: "Cards", memory: "Memory", model: "Model", learn: "Learn", debug: "Debug" };
const KIND_ICON = { chat: "chat", rp: "book", group: "users", studio: "sparkles" };
// Values the server stores or compares (knowledge kinds, truth and sources, thread kinds and statuses, proposal and
// fact status, fame, reply length, lore kinds) stay as they are; only the text on screen is English. An unknown value
// shows as it is.
const LABELS = {
  fakta: "fact", rahasia: "secret", pendapat: "opinion", perasaan: "feeling", janji: "promise", "salah paham": "misunderstanding",
  kenalan: "acquaintance", benar: "true", keliru: "false", "belum pasti": "unsure",
  "lihat sendiri": "saw it", "diberi tahu": "heard it", gosip: "gossip", menduga: "guessed",
  "janji temu": "appointment", misteri: "mystery", petunjuk: "clue", utang: "debt", dendam: "grudge", rencana: "plan", lain: "other",
  terbuka: "open", selesai: "done", gagal: "failed", batal: "dropped",
  menunggu: "pending", diterima: "accepted", ditolak: "rejected",
  terverifikasi: "verified", diperdebatkan: "disputed", "belum terverifikasi": "unverified",
  bintang: "star", terkenal: "famous", "dikenal di lingkungannya": "known locally", biasa: "ordinary",
  pendek: "short", sedang: "medium", panjang: "long",
  istilah: "term", tempat: "place", faksi: "faction", benda: "object", peristiwa: "event",
};
const lab = (v) => (Object.prototype.hasOwnProperty.call(LABELS, v) ? LABELS[v] : v);
// Time-skip labels ("2 jam") are parsed by the server: buttons keep the label, the screen shows it in English.
const SKIP_UNITS = { menit: "minute", jam: "hour", hari: "day", minggu: "week", bulan: "month", tahun: "year" };
const skipLabel = (t) => String(t ?? "").replace(/^\s*(\d+)\s*(menit|jam|hari|minggu|bulan|tahun)\s*$/i,
  (m, n, u) => `${n} ${SKIP_UNITS[u.toLowerCase()]}${Number(n) === 1 ? "" : "s"}`);

function render({ model, el }) {
  // marimo may render into the same element again: drop the previous view's listeners first,
  // or every click runs twice and toggles undo themselves.
  if (el.__qrCleanup) el.__qrCleanup();
  const ac = new AbortController();
  const listen = (type, fn, capture) => el.addEventListener(type, fn, { capture: !!capture, signal: ac.signal });
  el.classList.add("qr");
  el.innerHTML = `
  <aside class="qr-side">
    <div class="qr-brand">${icon("sparkles")}<span>Qwen Chat RP</span></div>
    <div class="qr-new">
      <button class="qr-btn qr-primary" data-act="new" data-kind="chat">${icon("plus")}Chat</button>
      <button class="qr-btn" data-act="story-wizard">${icon("book")}Story</button>
      <button class="qr-btn" data-act="studio">${icon("sparkles")}Studio</button>
    </div>
    <label class="qr-search">${icon("search")}<input class="qr-search-in" placeholder="Search chats (Enter: search message text)"></label>
    <nav class="qr-chats"></nav>
    <div class="qr-side-foot">
      <div class="qr-backup"></div>
      <div class="qr-row"><button class="qr-btn qr-sm" data-act="save-db">${icon("download")}Save</button>
        <button class="qr-btn qr-sm" data-act="load-db">${icon("upload")}Load</button></div>
      <div class="qr-xfer" role="status" aria-live="polite" hidden><span class="qr-xfer-t"></span>
        <div class="qr-xfer-bar" role="progressbar" aria-label="Progress" aria-valuemin="0" aria-valuemax="100"><i></i></div></div>
    </div>
  </aside>
  <section class="qr-main">
    <header class="qr-top">
      <button class="qr-icon qr-toggle" data-act="toggle-side" aria-label="Chat list">${icon("menu")}</button>
      <div class="qr-title" title="Double-click to rename"></div>
      <div class="qr-chips"></div>
      <button class="qr-icon qr-toc-btn" data-act="toc" title="Chapters" hidden>${icon("bookmark")}</button>
      <button class="qr-icon" data-act="compact" title="Compact: condense old context">${icon("archive")}</button>
      <button class="qr-icon" data-act="open-tab" data-tab="story" title="Story and cards">${icon("book")}</button>
      <button class="qr-icon" data-act="open-tab" data-tab="chat" title="Settings">${icon("sliders")}</button>
    </header>
    <div class="qr-ctxbar"><div class="qr-ctxfill"></div></div>
    <div class="qr-status-panel" hidden></div>
    <div class="qr-body">
      <div class="qr-scroll" tabindex="0">
        <div class="qr-col">
          <button class="qr-btn qr-sm qr-more" data-act="load-more" hidden>Load earlier messages</button>
          <div class="qr-empty"></div>
          <div class="qr-list"></div>
          <div class="qr-live"></div>
        </div>
      </div>
      <aside class="qr-studio" hidden></aside>
      <button class="qr-jump" data-act="jump" hidden aria-label="Jump to the latest message">${icon("arrowdown")}</button>
    </div>
    <div class="qr-world" hidden></div>
    <div class="qr-composer">
      <div class="qr-conn" hidden role="status"></div>
      <div class="qr-notice" hidden></div>
      <div class="qr-speaker-bar" hidden></div>
      <div class="qr-pending" hidden></div>
      <div class="qr-statusline" hidden></div>
      <div class="qr-quest" hidden aria-label="Quest"></div>
      <div class="qr-phrases" hidden role="group" aria-label="Phrases to try"></div>
      <div class="qr-hw" hidden aria-live="polite"></div>
      <form class="qr-form">
        <button type="button" class="qr-icon" data-act="attach" title="Attach files" aria-label="Attach files">${icon("clip")}</button>
        <button type="button" class="qr-icon" data-act="impersonate" title="Draft my reply (impersonate)" aria-label="Draft my reply (impersonate)">${icon("wand")}</button>
        <textarea class="qr-input" rows="1" dir="auto" aria-label="Message" placeholder="Send a message · Enter to send · Shift+Enter for a new line · /ooc /note /chapter /remember /studio /koreksi"></textarea>
        <button type="button" class="qr-note-chip" data-act="open-tab" data-tab="chat" hidden></button>
        <button type="button" class="qr-icon qr-hw-btn" data-act="help-write" title="Help me write: turn your draft into German or English" aria-label="Help me write">${icon("pen")}</button>
        <button type="button" class="qr-icon qr-mic" data-act="dictate" title="Dictate" aria-label="Dictate" aria-pressed="false">${icon("mic")}</button>
        <button type="submit" class="qr-send" aria-label="Send">${icon("send")}</button>
      </form>
    </div>
    <div class="qr-drop" hidden>Drop files to attach</div>
  </section>
  <aside class="qr-drawer" hidden>
    <div class="qr-drawer-head"><div class="qr-tabs"></div><button class="qr-icon" data-act="close-drawer" aria-label="Close">${icon("x")}</button></div>
    <div class="qr-drawer-body"></div>
  </aside>
  <div class="qr-modal" hidden><div class="qr-modal-box" role="dialog" aria-modal="true"><div class="qr-modal-head"><span class="qr-modal-title"></span>
    <button class="qr-icon" data-act="close-modal" aria-label="Close">${icon("x")}</button></div><div class="qr-modal-body"></div></div></div>
  <div class="qr-toasts"></div>
  <div class="qr-cheers" role="status" aria-live="polite"></div>
  <input type="file" class="qr-file-db" accept=".sqlite,.db" hidden>
  <input type="file" class="qr-file-att" multiple hidden>
  <input type="file" class="qr-file-card" accept=".json,.png" hidden>
  <input type="file" class="qr-file-avatar" accept="image/*" hidden>`;

  const $ = (q) => el.querySelector(q);
  const scroll = $(".qr-scroll"), list = $(".qr-list"), liveBox = $(".qr-live"), input = $(".qr-input");
  const drawer = $(".qr-drawer"), dbody = $(".qr-drawer-body"), modal = $(".qr-modal");
  // trAsked: the reply version (root → root:content hash) whose translation was asked for; trFail: when it last failed
  const state = { tab: "chat", pending: [], open: new Set(), trOpen: new Set(), trAsked: new Map(), trFail: new Map(), cardView: null, learn: false, studioCard: null, libFilter: "",
    cards: new Map(),
    // learning: settings changed here before the server echoes them, lines heard (listen first), cloze answers, word
    // orders by line (asked when, failed why), the open line card, deck filter, challenge, session, skills, writing
    // help, recorder, voices
    setOv: {}, heard: new Set(), cloze: new Map(), wo: new Map(), woAsk: new Map(), woErr: new Map(), lc: null, deckKind: "all", ch: null, sess: null,
    skills: null, hw: null, rec: null, sttWait: new Map(), noVoice: new Set(), playing: null, pitches: new Map(), lsig: "",
    // the latest request id per answer kind, modals waiting for the one holding input to close, dictation generation
    req: {}, modalQueue: [], dictGen: 0, guards: new Map(),
    // game mode: its panel for the open chat, the word collection and its filter, the daily five, the boss, and per
    // chat the text inserted into the draft (phrase chips, writing help): it goes with the message as not typed
    game: null, coll: null, collF: "all", collN: 120, daily: null, boss: null, bossOpen: false, ins: new Map(),
    // the reader: the comprehension quest being judged (its id), replies whose quick question is being answered
    // (root -> when), the Me view and its request
    pickWait: null, quizWait: new Map(), me: null, meWait: 0,
    // the trace (Debug tab) and the "Why?" view of replies (id -> {open, wait, error, lines, requests, n})
    trace: null, traceKind: "", traceWait: false, why: new Map(), sigWait: 0, sigText: "" };
  const rootActive = () => el.getRootNode().activeElement || document.activeElement;
  const els = new Map();
  const fol = follower(scroll, (on) => { $(".qr-jump").hidden = on; });
  const ro1 = new ResizeObserver(() => { fol.stick(); placeCard(); });
  ro1.observe($(".qr-col"));

  // Commands carry a sequence number and stay in the outbox until Python acknowledges them. The command traitlet is
  // synced as a value and marimo merges updates that queue up while the kernel is busy (only the last arrives), so
  // every message repeats all unacknowledged commands before its last one; Python skips the ones it already ran.
  // A big command (attachments, a piece of a database, a recording) ends its message: the commands after it wait for
  // its ack instead of carrying its payload again each. A message without an answer is sent again after a while.
  const sid = Math.random().toString(36).slice(2) + Date.now().toString(36);
  const BIG = 64 * 1024;
  const sizeOf = (v) => (typeof v === "string" ? v.length : Array.isArray(v) ? v.reduce((n, x) => n + sizeOf(x), 0)
    : v && typeof v === "object" ? Object.values(v).reduce((n, x) => n + sizeOf(x), 0) : 8);
  let outbox = [], seq = 0, flushTimer = 0, retryTimer = 0, retryMs = 0, connTimer = 0;
  const acked = new Set();  // run on every ack with its sequence number
  // This browser's storage (drafts, what goes again after a reload). Any access may fail (a private window, a sandboxed
  // frame): everything works without it.
  const stor = (kind) => { try { return window[kind] || null; } catch (e) { return null; } };
  const sget = (kind, k) => { try { const st = stor(kind); return st ? st.getItem(k) : null; } catch (e) { return null; } };
  const sset = (kind, k, v) => { try { const st = stor(kind); if (!st) return false; st.setItem(k, v); return true; } catch (e) { return false; } };
  const sdel = (kind, k) => { try { const st = stor(kind); if (st) st.removeItem(k); } catch (e) { /* nothing was kept */ } };
  // Heartbeat: Python bumps "beat" every 2 s from a thread of its own. Beat on time and a command unanswered for a
  // while: the notebook is busy with it ("Working…"). No beat for a while: the connection is lost; unanswered commands
  // go again every 2 s, and after a longer silence the page reloads itself (a fresh connection), keeping the draft and
  // the unanswered commands, which go once more after the reload.
  const LOST_MS = 8000, RELOAD_MS = 25000, WORKING_MS = 6000;
  let hasBeat = model.get("beat") != null, beatAt = Date.now(), visibleSince = Date.now(), conn = "";
  const beatAge = () => Date.now() - beatAt;
  const isLost = () => hasBeat && beatAge() >= LOST_MS;
  const post = (s, batch) => {
    try { model.set("command", { n: Date.now() + Math.random(), sid: s, batch }); model.save_changes(); }
    catch (e) { /* no connection: the retry sends it again */ }
  };
  const flush = (retry = false) => {
    flushTimer = 0;
    if (outbox.length) {
      const b = outbox.findIndex((o) => o.big);
      const head = b < 0 ? outbox : outbox.slice(0, b + 1);
      if (retry || head.some((o) => !o.sent)) {
        head.forEach((o) => { o.sent = true; });
        post(sid, head.map((o) => o.cmd));
      }
    }
    armRetry();
  };
  // Unanswered commands go again every 2 s while the connection is lost (a big one every 15 s); otherwise after 8 s,
  // then 16, 32… up to 2 minutes (a big one first after 30 s).
  function armRetry(now = false) {
    if (!outbox.length) { clearTimeout(retryTimer); retryTimer = 0; retryMs = 0; return; }
    if (retryTimer && !now) return;
    clearTimeout(retryTimer);
    const big = outbox.some((o) => o.big);
    retryMs = isLost() ? (big ? 15000 : 2000)
      : retryMs ? Math.min(retryMs * 2, 120000) : outbox.some((o) => o.big && o.sent) ? 30000 : 8000;
    retryTimer = setTimeout(() => { retryTimer = 0; flush(true); }, retryMs);
  }
  // The line above the message box: working on it (quiet), connection lost (with Reload), the kernel not answering.
  // A notebook without a heartbeat gets the old notice after 6 s without an answer.
  function syncConn() {
    const box = $(".qr-conn");
    const age = outbox.length ? Date.now() - outbox[0].t : 0;
    const was = conn;
    if (hasBeat) {
      if (isLost()) { maybeReload(); conn = state.gaveUp ? "dead" : "lost"; }
      else conn = age >= WORKING_MS ? "working" : "";
    } else conn = age >= 6000 ? "slow" : "";
    if (conn === "lost" && was !== "lost" && was !== "dead") armRetry(true);
    if (box) {
      const reload = `<button type="button" class="qr-btn qr-sm" data-act="reload-page">Reload</button>`;
      const html = conn === "working" ? `<i class="qr-conn-dot" aria-hidden="true"></i><span>Working…</span>`
        : conn === "lost" ? `${icon("warn")}<span>Connection to the notebook lost. Reconnecting…</span>${reload}`
        : conn === "dead" ? `${icon("warn")}<span>The notebook kernel is not answering. Restart it in Molab.</span>${reload}`
        : conn === "slow" ? `${icon("warn")}<span>No answer from the notebook for ${Math.round(age / 1000)} s (connection lost, or a long task running). What you did last goes through when it answers.</span>`
        : "";
      box.hidden = !html;
      box.classList.toggle("quiet", conn === "working");
      if (box._html !== html) { box._html = html; box.innerHTML = html; }
    }
    const need = hasBeat || outbox.length;
    if (need && !connTimer) connTimer = setInterval(syncConn, 1000);
    if (!need && connTimer) { clearInterval(connTimer); connTimer = 0; }
  }
  // The page reloads itself after a long silence: only while it is on screen (and has been for a moment), never over a
  // window holding typed text, at most once in 2 minutes; after two reloads within 5 minutes it stops and says so.
  // Without session storage it cannot count its reloads, so then it never reloads by itself (the Reload button stays).
  function reloadLog() {
    const raw = sget("sessionStorage", "qr-reloads");
    if (raw === null) { if (!sset("sessionStorage", "qr-reloads-probe", "1")) return null; sdel("sessionStorage", "qr-reloads-probe"); }
    let log = [];
    try { log = JSON.parse(raw || "[]"); } catch (e) { log = []; }
    return (Array.isArray(log) ? log : []).filter((t) => typeof t === "number" && Date.now() - t < 300000);
  }
  function maybeReload() {
    if (state.reloading || beatAge() < RELOAD_MS) return;
    if (document.visibilityState === "hidden" || Date.now() - visibleSince < 10000 || modalDirty()) return;
    const log = reloadLog();
    if (!log) return;
    if (log.length >= 2) { state.gaveUp = true; return; }
    if (log.length && Date.now() - log[log.length - 1] < 120000) return;
    if (!sset("sessionStorage", "qr-reloads", JSON.stringify(log.concat([Date.now()])))) return;
    state.reloading = true;
    keepForReload();
    reloadPage();
  }
  // What a reload must not lose: the draft of the open chat and the commands not acknowledged yet (big ones are
  // dropped, a file is too large to keep: the page asks for it again after the reload).
  function keepForReload() {
    const cid = get("chat").id;
    if (cid) saveDraft(cid, input.value);
    const cmds = outbox.filter((o) => !o.big).map((o) => o.cmd), big = outbox.length - cmds.length;
    if (cmds.length || big) sset("localStorage", "qr-replay", JSON.stringify({ sid, t: Date.now(), cmds, big }));
  }
  function reloadPage() {
    if (typeof window.__qrReload === "function") { window.__qrReload(); return; }  // a test stands in for the reload
    try { window.top.location.reload(); } catch (e) { try { window.location.reload(); } catch (e2) { /* nothing left to try */ } }
  }
  // After a reload: the commands the page before it had not seen acknowledged go once more, under that page's id
  // (Python skips what it ran already); a dropped file is asked for again. Cleared on that id's ack, or after 10 min.
  function replayKept() {
    const raw = sget("localStorage", "qr-replay");
    if (!raw) return;
    let r = null;
    try { r = JSON.parse(raw); } catch (e) { r = null; }
    if (!r || typeof r.sid !== "string" || !r.sid || r.sid === sid || !(Date.now() - Number(r.t || 0) < 600000)) { sdel("localStorage", "qr-replay"); return; }
    const cmds = (Array.isArray(r.cmds) ? r.cmds : []).filter((c) => c && typeof c === "object" && typeof c.action === "string" && Number.isFinite(c._seq));
    if (r.big) toast("A file you sent just before the page reloaded did not arrive. Please add it again.", "warn", true);
    if (!cmds.length) { sdel("localStorage", "qr-replay"); return; }
    if (r.big) sset("localStorage", "qr-replay", JSON.stringify({ ...r, big: 0 }));  // asked once
    state.replay = { sid: r.sid, last: Math.max(...cmds.map((c) => c._seq)) };
    post(r.sid, cmds);
  }
  // returns the command's sequence number (its ack says when Python ran it)
  const send = (action, extra = {}) => {
    const cmd = { action, ...extra, _seq: ++seq };
    outbox.push({ cmd, big: sizeOf(extra) > BIG, sent: false, t: Date.now() });
    if (!flushTimer) flushTimer = setTimeout(flush, 0);
    syncConn();
    return cmd._seq;
  };
  const onAck = () => {
    const a = model.get("ack") || {};
    const r = state.replay;
    if (r && a.sid === r.sid) { if (a.seq >= r.last) { state.replay = null; sdel("localStorage", "qr-replay"); } return; }
    if (a.sid !== sid) return;
    outbox = outbox.filter((o) => o.cmd._seq > a.seq);
    clearTimeout(retryTimer); retryTimer = 0; retryMs = 0;
    if (outbox.length) outbox[0].t = Math.max(outbox[0].t, Date.now() - 1000);  // the notebook answers: count afresh
    flush();
    syncConn();
    for (const fn of [...acked]) fn(a.seq);
  };
  model.on("change:ack", onAck);
  // a beat: the notebook is there. Back after a silence: what is unanswered goes again at once.
  const onBeat = () => {
    const wasLost = isLost();
    hasBeat = true; beatAt = Date.now(); state.gaveUp = false;
    if (wasLost && outbox.length) { clearTimeout(retryTimer); retryTimer = 0; retryMs = 0; flush(true); }
    syncConn();
  };
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState !== "hidden") visibleSince = Date.now();
    syncConn();
  }, { signal: ac.signal });
  // A learning request carries a request id (random start: another tab's ids differ); only the answer to the latest
  // request of its kind is shown. kind: the aux kind the answer comes back as.
  let reqN = Math.floor(Math.random() * 1e9);
  const ask = (action, kind, payload = {}) => { const req = ++reqN; state.req[kind] = req; send(action, { ...payload, req }); return req; };
  // Redrawing a drawer section: while a field in it has focus the redraw waits until focus leaves the section
  // (redrawing under the cursor breaks typing and the phone keyboard). With keep, text typed and not saved yet stays.
  const TEXT_FIELDS = "input:not([type]), input[type=text], textarea";
  const fieldKey = (n) => {
    const row = n.closest("[data-kid],[data-tid],[data-pid],[data-sec],[data-entry]");
    const id = row ? ["kid", "tid", "pid", "sec", "entry"].map((k) => row.dataset[k] ?? "").join("/") : "";
    return `${id}|${n.className}|${n.dataset.field || ""}|${n.dataset.set || ""}|${"system" in n.dataset ? "system" : ""}`;
  };
  const waiting = new Set();
  const redraw = (box, html, keep = false) => {
    if (!box) return;
    const f = rootActive();
    if (f && box.contains(f) && /^(INPUT|TEXTAREA|SELECT)$/.test(f.tagName)) { box._redraw = [html, keep]; waiting.add(box); return; }
    const typed = new Map(), chat = String(get("chat").id || "");
    if (keep && box.dataset.chat === chat)
      box.querySelectorAll(TEXT_FIELDS).forEach((n) => { if (n.value !== n.defaultValue) typed.set(fieldKey(n), n.value); });
    box._redraw = null; waiting.delete(box);
    box.innerHTML = typeof html === "function" ? html() : html;
    box.dataset.chat = chat;
    if (typed.size) box.querySelectorAll(TEXT_FIELDS).forEach((n) => { const k = fieldKey(n); if (typed.has(k)) n.value = typed.get(k); });
  };
  let pointerDown = false;
  const flushRedraws = () => {
    if (pointerDown) return;  // a click inside the section is under way: its button must still be there for the click
    for (const box of [...waiting]) {
      if (!box.isConnected || !box._redraw) { waiting.delete(box); continue; }
      const f = rootActive();
      if (!(f && box.contains(f) && /^(INPUT|TEXTAREA|SELECT)$/.test(f.tagName))) redraw(box, ...box._redraw);
    }
  };
  listen("focusout", () => setTimeout(flushRedraws, 0), true);
  listen("pointerdown", () => { pointerDown = true; }, true);
  for (const ev of ["pointerup", "pointercancel"]) listen(ev, () => setTimeout(() => { pointerDown = false; flushRedraws(); }, 60), true);
  const get = (k) => model.get(k) || {};
  const toast = (text, kind = "info", long = false) => {
    const t = document.createElement("div");
    t.className = `qr-toast qr-${kind}`;
    t.textContent = text;
    t.addEventListener("click", () => t.remove());
    $(".qr-toasts").appendChild(t);
    setTimeout(() => t.remove(), long ? 12000 : 4500);
  };
  // A failed request: the server may have said so in a toast already; otherwise say it here.
  const failToast = (text) => { if (!(state.srvToast && Date.now() - state.srvToast < 1500)) toast(text, "warn"); };
  // Once per key within ms (a double click sends one command).
  const guard = (key, ms = 2500) => {
    const now = Date.now();
    if ((state.guards.get(key) || 0) > now) return false;
    state.guards.set(key, now + ms);
    return true;
  };
  const BUSY_HINT = "Wait for the reply to finish or click Stop first.";

  // ---------- modal ----------
  // A modal that holds input (typed text, a recording, a session under way, an edit being saved) is not replaced by a
  // late answer: the answer opens once that modal closes. Escape, the backdrop and the close button ask before typed
  // text is lost. Focus moves into the modal, stays inside it while it is open, and goes back where it was.
  const modalBox = $(".qr-modal-box"), modalBody = $(".qr-modal-body");
  const FOCUSABLE = 'button:not([disabled]), [href], input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), summary, [tabindex]:not([tabindex="-1"])';
  const modalDirty = () => !modal.hidden && [...modalBody.querySelectorAll("input:not(.qr-cmp), textarea, select")].some((n) =>
    (n.type === "checkbox" || n.type === "radio" ? n.checked !== n.defaultChecked
      : n.tagName === "SELECT" ? [...n.options].some((o) => o.selected !== o.defaultSelected) : n.value !== n.defaultValue));
  const recInModal = () => (!!(state.rec && state.rec.box && modal.contains(state.rec.box))
    || [...state.sttWait.values()].some((w) => w.box && modal.contains(w.box)));
  const modalHeld = () => !modal.hidden && (modalDirty() || recInModal() || !!state.editSave || !!(state.sess && state.sess.steps[state.sess.i])
    || !!state.bossOpen);
  // what the modal on screen holds ends with it: its recording, the wait for its text, a save in flight, the session
  function leaveModal(keepSess) {
    if (state.rec && state.rec.box && modal.contains(state.rec.box)) stopRec(true);
    for (const [k, w] of [...state.sttWait]) if (w.box && modal.contains(w.box)) { clearTimeout(w.timer); state.sttWait.delete(k); }
    state.editSave = null;
    if (!keepSess) state.sess = null;
    if (state.bossOpen) { state.bossOpen = false; stopSpeech(); }
  }
  function focusModal() {
    const n = modalBody.querySelector("textarea, input:not([type=checkbox]):not([type=hidden]), select") || modalBody.querySelector(FOCUSABLE)
      || modalBox.querySelector('[data-act="close-modal"]');
    if (n) n.focus({ preventScroll: true });
  }
  // opts: wizard (the story wizard), kind "session" (a step of the running session)
  const openModal = (title, html, opts = {}) => {
    if (modal.hidden) state.modalReturn = rootActive();
    else leaveModal(opts.kind === "session");
    state.wizard = !!opts.wizard;
    $(".qr-modal-title").textContent = title;
    modalBox.setAttribute("aria-label", title);
    modalBody.innerHTML = html;
    modal.hidden = false;
    if (!modal.contains(rootActive())) focusModal();
  };
  const closeModal = () => {
    leaveModal(false);
    state.wizard = false;
    modal.hidden = true; modalBody.innerHTML = "";
    const back = state.modalReturn;
    state.modalReturn = null;
    const next = state.modalQueue.shift();
    if (next) { next.open(); if (!modal.hidden) { state.modalReturn = back; return; } }
    if (back && back.isConnected && typeof back.focus === "function") back.focus({ preventScroll: true });
  };
  // the user closes it (Escape, backdrop, close button): typed text is only dropped after a yes
  const askCloseModal = () => {
    if (modalDirty() && !confirm("Discard what you typed in this window?")) return;
    closeModal();
  };
  // the edit is acknowledged: close, unless the server refused it (its toast arrives before the ack)
  acked.add((s) => {
    const p = state.editSave;
    if (!p || s < p.seq) return;
    state.editSave = null;
    if (!p.refused) { closeModal(); return; }
    p.btn.disabled = false; p.btn.textContent = "Save";
    if (p.hint) { p.hint.hidden = false; p.hint.querySelector("span").textContent = `${p.refused} Your text stays here.`; }
  });
  // An answer that opens a modal: now, or after the modal that holds input closes (newest of a kind kept).
  function showLate(title, open) {
    if (!modalHeld()) { open(); return; }
    state.modalQueue = state.modalQueue.filter((x) => x.title !== title).concat([{ title, open }]).slice(-3);
    toast(`${title} is ready. It opens when you close this window.`);
  }
  // Chat settings as the server has them, with the ones changed here applied until the server answers.
  const sets = () => ({ ...(get("chat").settings || {}), ...state.setOv });
  // Preferences of this browser only (not chat settings): the line card, the dictation language.
  const pref = (k, d) => { try { const v = localStorage.getItem(k); return v === null ? d : v; } catch (e) { return d; } };
  const setPref = (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* private window: this session only */ } state.prefs = { ...(state.prefs || {}), [k]: v }; };
  const prefNow = (k, d) => (state.prefs && k in state.prefs ? state.prefs[k] : pref(k, d));
  const cardOn = () => prefNow("qr-lc", "1") !== "0";
  const dictLang = () => (prefNow("qr-dlang", "de") === "en" ? "en" : "de");

  // theme follows marimo (dark class on the page) or the OS
  const syncTheme = () => {
    const d = document.documentElement, b = document.body;
    const dark = d.classList.contains("dark") || b.classList.contains("dark") || d.dataset.theme === "dark" ||
      (!d.classList.contains("light") && window.matchMedia("(prefers-color-scheme: dark)").matches);
    el.dataset.theme = dark ? "dark" : "light";
  };
  syncTheme();
  const themeObs = new MutationObserver(syncTheme);
  themeObs.observe(document.documentElement, { attributes: true, attributeFilter: ["class", "data-theme"] });
  themeObs.observe(document.body, { attributes: true, attributeFilter: ["class"] });

  // ---------- sidebar ----------
  function renderChats() {
    const chats = model.get("chats") || [], cur = get("chat").id;
    const q = $(".qr-search-in").value.trim().toLowerCase();
    const groups = { Stories: [], Studio: [], Chat: [] };
    for (const c of chats) {
      if (q && !c.title.toLowerCase().includes(q) && !(c.story_title || "").toLowerCase().includes(q)) continue;
      (c.kind === "rp" || c.kind === "group" ? groups.Stories : c.kind === "studio" ? groups.Studio : groups.Chat).push(c);
    }
    // each row opens with its own button, so the list works with Tab and Enter too
    $(".qr-chats").innerHTML = Object.entries(groups).filter(([, v]) => v.length).map(([g, v]) => `
      <div class="qr-group">${g}</div>
      ${v.map((c) => `<div class="qr-chat ${c.id === cur ? "on" : ""}" data-chat="${Number(c.id)}">
        <button type="button" class="qr-chat-open" data-act="select-chat" data-id="${Number(c.id)}" ${c.id === cur ? 'aria-current="true"' : ""}>${icon(KIND_ICON[c.kind] || "chat")}<span class="qr-chat-t" title="${esc(c.title)}" dir="auto">${esc(c.title)}</span></button>
        <button class="qr-icon qr-xs" data-act="rename-chat" data-id="${Number(c.id)}" title="Rename" aria-label="Rename ${esc(c.title)}">${icon("edit")}</button>
        <button class="qr-icon qr-xs" data-act="delete-chat" data-id="${Number(c.id)}" title="Delete" aria-label="Delete ${esc(c.title)}">${icon("trash")}</button></div>`).join("")}`).join("")
      || `<div class="qr-muted qr-pad">No chats yet.</div>`;
  }
  function renderBackup() {
    const b = get("backup");
    $(".qr-backup").innerHTML = b.enabled
      ? `${icon("cloud")}<span>${b.busy ? "Backup…" : b.last_error ? "Backup failed" : `Saved ${ago(b.last_ok)}`}${b.dirty ? " · unsaved changes" : ""}</span>`
      : `${icon("cloud")}<span>HF backup off · add a token in the Backup cell</span>`;
    $(".qr-backup").title = b.last_error || b.repo || "";
  }

  // ---------- top bar ----------
  function renderTop() {
    const c = get("chat"), s = get("server"), ctx = get("ctx"), p = get("panels");
    $(".qr-title").textContent = c.title || "New chat";
    const phaseCls = s.phase === "ready" ? "ok" : s.phase === "failed" ? "bad" : s.phase === "idle" ? "off" : "wait";
    const short = (s.preset || "Model not running").split(" · ")[0];
    const preset = (get("boot").presets || []).find((x) => x.name === s.preset);
    const lvl = (c.settings || {}).thinking || (preset ? preset.thinking[preset.thinking.length - 1] : "");
    const pct = ctx.max ? Math.min(100, (ctx.used / ctx.max) * 100) : 0;
    const ctxTitle = ctx.max ? `prompt ${fmtN(ctx.used)} / ${fmtN(ctx.max)} tokens${ctx.reserve ? ` · reply room ${fmtN(ctx.reserve)}` : ""} · auto compaction at ${Math.round((ctx.at || 0.8) * 100)}%` : "";
    $(".qr-chips").innerHTML = `
      <button class="qr-chip" data-act="open-tab" data-tab="model" title="${esc(s.preset || "")}"><i class="qr-dot ${phaseCls}"></i>${esc(short)}${s.ctx ? ` · ${Math.round(s.ctx / 1024)}K` : ""}</button>
      ${lvl ? `<span class="qr-chip qr-ghost" title="Thinking level">${icon("brain")}${esc(lvl)}</span>` : ""}
      ${ctx.max ? `<span class="qr-chip qr-ghost" title="${esc(ctxTitle)}">${pct.toFixed(0)}%</span>` : ""}
      ${p.time ? `<span class="qr-chip qr-ghost" title="World clock">${icon("clock")}${esc(p.time)}</span>` : ""}
      ${p.lang ? `<span class="qr-chip qr-ghost" title="Your character's ${esc(p.lang.label)} level; it rises as you play">${icon("book")}${esc(p.lang.label)} ${esc(p.lang.band)} · ${p.lang.value}</span>` : ""}`;
    $(".qr-ctxfill").style.width = `${pct}%`;
    $(".qr-ctxfill").classList.toggle("warn", pct > 85);
    const note = (c.settings || {}).note;
    $(".qr-note-chip").hidden = !note;
    $(".qr-note-chip").textContent = note ? `Note: ${note.slice(0, 40)}${note.length > 40 ? "…" : ""}` : "";
  }

  // ---------- panels (game format) ----------
  function renderPanels() {
    const p = get("panels");
    const sp = $(".qr-status-panel"), wp = $(".qr-world");
    const game = p.format === "game";
    sp.hidden = !game;
    wp.hidden = !game;
    if (!game) return;
    const bar = (s) => {
      const lo = s.min ?? 0, hi = s.max ?? 100;
      const pct = hi > lo ? Math.max(0, Math.min(100, ((s.value - lo) / (hi - lo)) * 100)) : 0;
      const ch = s.change && Math.abs(s.change.delta) >= 0.05 ? `<em class="${s.change.delta > 0 ? "up" : "dn"}">${s.change.delta > 0 ? "+" : ""}${Number(s.change.delta.toFixed(1))}</em>` : "";
      return `<div class="qr-stat" title="${esc(s.change ? s.change.reason || "" : "")}"><span>${esc(s.label)}</span>
        <div class="qr-sbar"><i style="width:${pct}%"></i></div><b>${Number(s.value)}</b>${ch}</div>`;
    };
    const status = Object.entries(p.status || {}).map(([k, v]) => `<span class="qr-tag">${esc(k)}: ${esc(Array.isArray(v) ? v.join(", ") : typeof v === "object" ? JSON.stringify(v) : v)}</span>`).join("");
    // Without GM mode only what your character can see of the people around: no plans, attitudes, knowledge.
    const npcs = Object.entries(p.gm_view ? p.characters_gm || {} : p.characters || {});
    const gmBtn = `<button class="qr-btn qr-sm ${p.gm_view ? "qr-primary" : ""}" data-act="gm-view" title="Show every character's state (spoiler)">GM mode</button>`;
    const npcHTML = p.time !== undefined ? `<details class="qr-npcs" data-key="npcs" ${state.open.has("npcs") ? "open" : ""}><summary>${icon("users")}${p.gm_view ? "All characters (GM mode)" : "Visible around you"} (${npcs.length}) ${gmBtn}</summary>
      ${npcs.map(([name, st]) => `<div class="qr-npc"><b>${esc(name)}</b> ${Object.entries(st).map(([k, v]) => `<span class="qr-tag">${esc(k)}: ${esc(Array.isArray(v) ? v.join(", ") : typeof v === "object" ? JSON.stringify(v) : String(v)).slice(0, 120)}</span>`).join("")}</div>`).join("")}</details>` : "";
    sp.innerHTML = `<div class="qr-sp-head">${icon("clock")}<b>${esc(p.time)}</b><span>·</span>${icon("map")}<span>${esc(p.location || "-")}</span>
        <span>·</span><span>Turn ${p.turn}</span>${p.story ? `<span class="qr-muted">· ${esc(p.story)}</span>` : ""}</div>
      ${p.stats && p.stats.length ? `<div class="qr-stats">${p.stats.map(bar).join("")}</div>` : ""}
      ${status ? `<div class="qr-tags">${status}</div>` : ""}
      ${(p.relations || []).length ? `<div class="qr-tags">${icon("users")}${p.relations.map((r) => `<span class="qr-tag" title="${esc(r.last)}">${esc(r.who)}: ${r.kind ? `${esc(r.kind)}, ` : ""}${esc(r.word)} (${r.score > 0 ? "+" : ""}${Math.round(r.score)})</span>`).join("")}</div>` : ""}${npcHTML}`;
    const open = state.open.has("world");
    wp.innerHTML = `<button class="qr-world-head" data-act="toggle-world">${icon("globe")}<b>World</b>
        <span class="qr-muted">${esc(p.weather || "")}</span>${(p.events || []).some((e) => e.new) ? '<i class="qr-dot ok"></i>' : ""}${icon(open ? "down" : "right")}</button>
      <div class="qr-world-body" ${open ? "" : "hidden"}>
        ${(p.events || []).map((e) => `<div class="qr-event ${e.new ? "new" : ""}"><span class="qr-muted">${esc(e.time)}</span> ${esc(e.text)}</div>`).join("") || '<div class="qr-muted">No news yet.</div>'}
        ${(p.time_skips || []).length ? `<div class="qr-skips">${icon("skip")}${p.time_skips.map((t) => `<button class="qr-btn qr-sm" data-act="time-skip" data-label="${esc(t)}">${esc(skipLabel(t))}</button>`).join("")}</div>` : ""}
      </div>`;
  }

  // ---------- history ----------
  // The page's copy of the history; everything here reads it (not the trait). Python sends the history whole (a chat
  // opened, Load earlier, a jump, on request) or as a patch of the last one sent: {patch, base, rev, order (every
  // item's key), upd (changed items), total, chapters}. A patch that does not fit (one got lost, a new page) is
  // dropped and the whole history asked for (history_full).
  let hist = { items: [], total: 0, chapters: [] }, histRev = null, histChat = null, fullAt = 0;
  const keyOf = (it) => it.key || `${it.kind}-${it.kind === "bot" ? it.root : it.id}`;
  const sigOf = new WeakMap();  // item -> its JSON
  function askFull() { if (Date.now() - fullAt < 4000) return; fullAt = Date.now(); send("history_full"); }
  // takes the trait's history; false when nothing changed on the page (a patch that did not fit)
  function takeHistory() {
    const h = model.get("history") || {};
    if (!h.patch) {
      hist = { ...h, items: Array.isArray(h.items) ? h.items : [], total: h.total || 0 };
      histRev = h.rev ?? null; histChat = h.chat_id ?? null; fullAt = 0;
      return true;
    }
    if (histRev === null || h.base !== histRev || (h.chat_id ?? null) !== histChat) { askFull(); return false; }
    const by = new Map(hist.items.map((it) => [keyOf(it), it]));
    for (const it of Array.isArray(h.upd) ? h.upd : []) by.set(keyOf(it), it);
    const items = [];
    for (const k of Array.isArray(h.order) ? h.order : []) { const it = by.get(k); if (!it) { askFull(); return false; } items.push(it); }
    hist = { items, total: h.total ?? items.length, chapters: h.chapters || [], rev: h.rev, chat_id: h.chat_id };
    histRev = h.rev;
    return true;
  }

  // ---------- messages ----------
  function toolChips(tools, key) {
    if (!tools || !tools.length) return "";
    const chips = toolChipList(tools, key);
    if (tools.length === 1) return `<div class="qr-tools">${chips}</div>`;
    // several calls fold into one line; opened, each call shows as before
    const k = `${key}-ts`, run = tools.some((t) => t.running), err = tools.filter((t) => t.error).length;
    return `<div class="qr-tools"><details class="qr-tool qr-toolset ${err ? "err" : ""}" data-key="${k}" ${state.open.has(k) ? "open" : ""}>
      <summary>${icon("tool")}<b>${tools.length} tools</b><span>${esc([...new Set(tools.map((t) => t.name))].join(", "))}</span>${run ? "<em>running…</em>" : err ? `<em>${err} failed</em>` : ""}</summary>
      <div class="qr-tools">${chips}</div></details></div>`;
  }
  function toolChipList(tools, key) {
    return `${tools.map((t, j) => {
      const k = `${key}-t${j}`;
      const st = t.running ? "running…" : t.error ? "failed" : "";
      let args = "";
      try { args = Object.values(JSON.parse(t.args || "{}")).map((v) => typeof v === "object" ? JSON.stringify(v) : String(v)).join(", ").slice(0, 80); } catch (e) { args = String(t.args || "").slice(0, 80); }
      return `<details class="qr-tool ${t.error ? "err" : ""}" data-key="${k}" ${state.open.has(k) ? "open" : ""}>
        <summary>${icon("tool")}<b>${esc(t.name)}</b><span>${esc(args)}</span>${st ? `<em>${st}</em>` : ""}</summary>
        <pre>${esc(t.result || (t.running ? "…" : ""))}</pre></details>`;
    }).join("")}`;
  }
  // Live thinking opens by itself outside stories; in a story it stays closed (it can spoil the scene) until opened,
  // and then stays open for the next replies too.
  const rpChat = () => ["rp", "group"].includes(get("chat").kind);
  function thinkBlock(key, text, label, live) {
    return `<details class="qr-think" data-key="${key}" ${state.open.has(key) || (live && !rpChat()) ? "open" : ""}>
      <summary>${icon("brain")}<span>${label}</span><span class="qr-muted">${fmtN(words(text))} words</span></summary>
      <div class="qr-think-box"><div class="qr-think-body">${esc(text)}</div></div>
      ${live ? '<button class="qr-btn qr-sm qr-think-follow" data-act="think-follow" hidden>Follow</button>' : ""}
      <button class="qr-btn qr-sm qr-think-full" data-act="think-full">Show full</button></details>`;
  }
  // Story replies: one block per paragraph with its Indonesian version (on hover, or under it once opened).
  const storyChat = () => ["rp", "group"].includes(get("chat").kind);
  function paraHTML(it) {
    const tr = it.tr_id || null;
    return it.content.split(/\n\s*\n/).map((s) => s.trim()).filter(Boolean).map((p, i) =>
      `<div class="qr-para" dir="auto">${speakers(md(p, state.learn))}${tr && tr[i] ? `<div class="qr-trid" lang="id" dir="auto">${esc(tr[i])}</div>` : ""}</div>`).join("");
  }
  // Asked once per version of a reply: Continue or an edit changes the text (and the server drops the old version),
  // so the new text is asked for again. After a failure pointing at it waits a minute; the button asks at once.
  function askTr(root, loud) {
    const it = hist.items.find((x) => x.kind === "bot" && x.root === root);
    const key = `${root}:${hashStr(it ? it.content : "")}`;
    if (state.trAsked.get(root) === key) return;
    if (!loud && Date.now() - (state.trFail.get(root) || 0) < 60000) return;
    state.trAsked.set(root, key);
    send("translate", { mid: root });
    if (loud) toast("Translating into Indonesian…");
  }
  const trBtn = (it) => storyChat() && !it.ooc ? `<button class="qr-icon qr-xs ${state.trOpen.has(it.root) ? "on" : ""}" data-act="tr-toggle" data-id="${it.root}" title="Indonesian translation" aria-label="Indonesian translation">${icon("learn")}</button>` : "";
  function actionsBar(it) {
    const sw = it.swipe && it.swipe[1] > 1
      ? `<span class="qr-swipe"><button class="qr-icon qr-xs" data-act="swipe" data-id="${it.id}" data-dir="-1">${icon("left")}</button>${it.swipe[0]}/${it.swipe[1]}<button class="qr-icon qr-xs" data-act="swipe" data-id="${it.id}" data-dir="1">${icon("right")}</button></span>` : "";
    const b = (act, ic, title, id = it.id) => `<button class="qr-icon qr-xs" data-act="${act}" data-id="${id}" title="${title}" aria-label="${title}">${icon(ic)}</button>`;
    const ba = (act, ic, title) => b(act, ic, title, it.answer_id || it.id);
    if (it.kind === "user") return `<div class="qr-actions">${sw}${it.has_note ? b("note-view", "eye", "System note for this turn") : ""}${b("copy", "copy", "Copy")}${b("edit", "edit", "Edit (creates a branch)")}${b("pin", "pin", it.pinned ? "Unpin" : "Pin")}${b("branch", "branch", "Branch from here")}${b("delete", "trash", "Delete")}</div>`;
    const drama = storyChat() && !it.ooc ? `<button class="qr-icon qr-xs qr-drama ${state.playing === it.root ? "on" : ""}" data-act="drama" data-id="${it.id}" title="Audio drama: read this reply aloud" aria-label="Audio drama: read this reply aloud" aria-pressed="${state.playing === it.root}">${icon("headphones")}</button>` : "";
    const wo = !!(state.why.get(it.id) || {}).open;
    const why = `<button type="button" class="qr-xs qr-whybtn ${wo ? "on" : ""}" data-act="why" data-id="${it.id}" title="Why? What the model did for this reply" aria-label="Why? What the model did for this reply" aria-expanded="${wo}">${icon("help")}Why?</button>`;
    return `<div class="qr-actions">${sw}${drama}${trBtn(it)}${why}${b("copy", "copy", "Copy")}${b("reroll", "refresh", "Regenerate")}${b("continue", "forward", "Continue")}${ba("edit", "edit", "Edit")}${ba("pin", "pin", it.pinned ? "Unpin" : "Pin")}${ba("chapter", "bookmark", "Mark chapter")}${ba("fact-check", "flag", "Fact-check")}${ba("continuity", "users", "Check continuity")}${storyChat() ? ba("guard", "eye", "Check the characters") : ""}${b("branch", "branch", "Branch from here")}${b("delete", "trash", "Delete")}</div>`;
  }
  function statsLine(st) {
    if (!st) return "";
    const bits = [];
    if (st.tokens) bits.push(`${fmtN(st.tokens)} tokens`);
    if (st.tps) bits.push(`${st.tps.toFixed(1)} tok/s`);
    if (st.think_s) bits.push(`thinking ${st.think_s.toFixed(0)} s`);
    if (st.tools) bits.push(`${st.tools} ${st.tools === 1 ? "tool" : "tools"}`);
    if (st.total_s) bits.push(`total ${st.total_s.toFixed(0)} s`);
    if (st.stopped) bits.push("stopped");
    return bits.length ? `<div class="qr-stats-line" title="${esc(st.model || "")}">${bits.join(" · ")}</div>` : "";
  }
  // Avatars go into one <style> per story (a class per character), not into every speaker paragraph.
  const avStyle = document.createElement("style");
  el.appendChild(avStyle);
  function syncAvatars() {
    const map = {}, css = [];
    (get("story").cards || []).filter((x) => x.role === "character").forEach((x) => {
      map[x.name.toLowerCase()] = { cls: x.avatar ? `qr-av-${x.id}` : "", name: x.name };
      if (x.avatar) css.push(`.qr .qr-av-${x.id}{background-image:url(data:image/png;base64,${x.avatar});background-size:cover;background-position:center}`);
    });
    const text = css.join("\n");
    if (avStyle.textContent !== text) avStyle.textContent = text;
    const sig = JSON.stringify(Object.entries(map).map(([k, v]) => [k, v.cls]));
    const changed = state.avSig !== undefined && state.avSig !== sig;
    state.avMap = map;
    state.avSig = sig;
    return changed;
  }
  function speakers(html) {
    const c = get("chat");
    if (c.kind !== "group") return html;
    const av = state.avMap || {};
    return html.replace(/<p><strong>([^<]{1,60})<\/strong>/g, (m, name) => {
      const key = name.replace(/[:：]$/, "").trim().toLowerCase();
      if (!(key in av)) return m;
      const img = av[key].cls ? `<span class="qr-avatar sm ${av[key].cls}"></span>` : `<span class="qr-avatar sm qr-noav">${icon("card")}</span>`;
      return `<p class="qr-speaker">${img}<strong>${name}</strong>`;
    });
  }
  // The speaker bar: with a large cast it shows who is in the scene (and the chosen speaker); everyone else is one
  // click away with a search, and the whole bar folds into one chip. The choice is remembered in this browser.
  function spkMode() {
    if (!state.spk) { try { state.spk = localStorage.getItem("qr-spk") || "scene"; } catch (e) { state.spk = "scene"; } }
    return state.spk;
  }
  function setSpk(mode) {
    state.spk = mode;
    try { localStorage.setItem("qr-spk", mode); } catch (e) { /* private window: this session only */ }
    renderSpeakerBar();
  }
  function renderSpeakerBar() {
    const c = get("chat"), bar = $(".qr-speaker-bar");
    const chars = Object.values(state.avMap || {});
    bar.hidden = c.kind !== "group" || !chars.length;
    if (bar.hidden) return;
    const f = rootActive();
    if (f && bar.contains(f) && f.classList.contains("qr-spk-q")) return;  // searching: do not redraw under the cursor
    const cur = ((c.settings || {}).speaker || "").toLowerCase(), single = (c.settings || {}).group_mode === "single";
    const lead = single ? "Model picks" : "GM (everyone)";
    const chip = (x) => `<button class="qr-chip ${cur === x.name.toLowerCase() ? "on" : ""}" data-act="speaker" data-name="${esc(x.name)}">${x.cls ? `<span class="qr-avatar sm ${x.cls}"></span>` : ""}${esc(x.name)}</button>`;
    const mode = spkMode();
    if (mode === "hidden") {
      const who = cur ? (chars.find((x) => x.name.toLowerCase() === cur) || { name: cur }).name : lead;
      bar.innerHTML = `<button class="qr-chip qr-ghost" data-act="spk-mode" data-mode="scene" title="Show the speaker choice">${icon("users")}Next: ${esc(who)}</button>`;
      return;
    }
    const small = chars.length <= 8, all = small || mode === "all";
    const here = new Set(Object.keys((get("panels") || {}).characters || {}).map((n) => n.toLowerCase()));
    const q = (state.spkQ || "").toLowerCase();
    const shown = all ? chars : chars.filter((x) => here.has(x.name.toLowerCase()) || cur === x.name.toLowerCase());
    bar.innerHTML = `<span class="qr-muted">Next:</span>
      <button class="qr-chip ${cur ? "" : "on"}" data-act="speaker" data-name="">${icon("users")}${lead}</button>
      ${small ? "" : all ? `<input class="qr-spk-q" placeholder="Search characters" value="${esc(state.spkQ || "")}"><button class="qr-chip qr-ghost" data-act="spk-mode" data-mode="scene">Scene only</button>`
        : `<button class="qr-chip qr-ghost" data-act="spk-mode" data-mode="all">All characters (${chars.length})</button>`}
      <label class="qr-check"><input type="checkbox" class="qr-single" ${single ? "checked" : ""}> one character per reply</label>
      <button class="qr-icon qr-xs" data-act="spk-mode" data-mode="hidden" title="Hide" aria-label="Hide the speaker choice">${icon("x")}</button>
      <div class="qr-spk-list ${all && !small ? "all" : ""}">${shown.map(chip).join("") || (all ? "" : '<span class="qr-muted">No other characters in the scene.</span>')}</div>`;
    if (q && all) filterSpk(q);
  }
  function filterSpk(q) {
    $(".qr-speaker-bar").querySelectorAll(".qr-spk-list .qr-chip").forEach((b) => { b.hidden = !b.dataset.name.toLowerCase().includes(q); });
  }
  function itemHTML(it) {
    const chap = it.chapter ? `<div class="qr-chapter">${icon("bookmark")}${esc(it.chapter)}</div>` : "";
    if (it.kind === "summary") {
      const k = `sum-${it.id}`;
      return `<div class="qr-msg qr-summary-row"><details class="qr-summary" data-key="${k}" ${state.open.has(k) ? "open" : ""}>
        <summary>${icon("archive")}Context condensed · messages ${it.range[0]}–${it.range[1]}${it.level === "era" ? " (era)" : ""}</summary>
        <div class="qr-md">${md(it.text)}</div></details></div>`;
    }
    if (it.kind === "user") {
      if (it.time_skip) return `${chap}<div class="qr-msg qr-skip-row" data-id="${it.id}"><span class="qr-pill">${icon("skip")}Time skip: ${esc(skipLabel(it.time_skip))}</span>${actionsBar(it)}</div>`;
      const atts = (it.attachments || []).map((a) => `<span class="qr-att">${icon("clip")}${esc(a.split(":").slice(1).join(":") || a)}</span>`).join("")
        + (it.notes || []).map((n) => `<span class="qr-att warn">${esc(n)}</span>`).join("");
      return `${chap}<div class="qr-msg qr-user ${it.ooc ? "ooc" : ""} ${it.pinned ? "pinned" : ""}" data-id="${it.id}">
        ${atts ? `<div class="qr-atts">${atts}</div>` : ""}
        <div class="qr-bubble" dir="auto">${it.ooc ? '<span class="qr-ooc">OOC</span>' : ""}${esc(it.content).replace(/\n/g, "<br>")}</div>
        ${corrHTML(it)}${actionsBar(it)}</div>`;
    }
    const k = `m${it.root}`;
    const think = it.reasoning ? thinkBlock(`${k}-th`, it.reasoning, `Thought${it.stats && it.stats.think_s ? ` for ${it.stats.think_s.toFixed(0)} s` : ""}`) : "";
    const dice = (it.dice || []).map((d) => `<span class="qr-dice ${d.success ? "ok" : "bad"}">${icon("dice")}${esc(d.event)} · ${Math.round(d.odds * 100)}% · ${d.success ? "success" : "failed"}</span>`).join("");
    const flags = (it.flags || []).map((f) => `<span class="qr-flag" title="${esc(f.text)}">${icon("warn")}${esc(f.text.length > 70 ? f.text.slice(0, 70) + "…" : f.text)}</span>`).join("");
    const cont = [...(it.continuity || []), ...(it.guard || []).map((x) => ({ ...x, kind: `${x.kind === "acts_for_player" ? "plays the player" : x.kind}${x.severity === "high" ? " (severe)" : ""}` }))].map((x) => `<div class="qr-fact">${icon("warn")}<div><b>${esc(x.kind)}${x.who ? ` · ${esc(x.who)}` : ""}</b><br>${esc(x.text)}${x.fix ? ` <span class="qr-muted">→ ${esc(x.fix)}</span>` : ""}</div></div>`).join("");
    const facts = cont + (it.fact_warnings || []).map((f) => `<div class="qr-fact">${icon("flag")}<div><b>${esc(f.claim)}</b><br>${esc(f.correction)} ${f.source && /^https?:/.test(f.source) ? `<a href="${esc(f.source)}" target="_blank" rel="noopener noreferrer">source</a>` : esc(f.source || "")}</div></div>`).join("");
    const choices = it.choices && it.choices.problems && it.root === state.lastBot ? `<div class="qr-choices">${it.choices.problems.map((p, pi) => `
      <div class="qr-problem"><div class="qr-q">${esc(p.question)}</div>
      ${p.options.map((o, oi) => `<div class="qr-opt"><button class="qr-opt-main" data-act="choose" data-text="${esc(o)}">${esc(o)}</button>
        <button class="qr-icon qr-xs" data-act="choose-edit" data-text="${esc(o)}" title="Edit first">${icon("edit")}</button></div>`).join("")}</div>`).join("")}</div>` : "";
    return `${chap}<div class="qr-msg qr-bot ${it.ooc ? "ooc" : ""} ${it.pinned ? "pinned" : ""} ${state.trOpen.has(it.root) ? "tr-open" : ""}" data-id="${it.id}" data-root="${it.root}">
      ${think}${toolChips(it.tools, k)}
      ${dice ? `<div class="qr-dices">${dice}</div>` : ""}
      <div class="qr-md" dir="auto">${it.ooc ? '<span class="qr-ooc">OOC</span>' : ""}${storyChat() && !it.ooc ? paraHTML(it) : speakers(md(it.content, state.learn))}</div>
      ${it.partial ? `<div class="qr-partial">${icon("warn")}Reply cut off. <button class="qr-btn qr-sm" data-act="continue" data-id="${it.id}">Continue</button></div>` : ""}
      ${it.error ? `<div class="qr-error">${esc(it.error)}</div>` : ""}
      ${flags ? `<div class="qr-flags">${flags}<button class="qr-btn qr-sm" data-act="reroll" data-id="${it.id}">${icon("refresh")}Regenerate</button></div>` : ""}
      ${facts}${choices}${quizHTML(it)}${statsLine(it.stats)}${actionsBar(it)}${whyHTML(it)}</div>`;
  }
  // ---- the quick question under a German reply (game mode): optional, put away with one click, never a modal ----
  function quizHTML(it) {
    const z = it.quiz;
    if (!z || typeof z !== "object" || !storyChat() || it.ooc) return "";
    const opts = Array.isArray(z.options) ? z.options.map(String) : [];
    if (!opts.length) return "";
    const picked = z.picked == null ? null : Number(z.picked), done = picked != null, ans = Number(z.answer);
    const wait = !done && state.quizWait.has(it.root);
    const opt = (o, i) => {
      const cls = done ? (i === ans ? " ok" : i === picked ? " miss" : "") : "";
      return `<button type="button" class="qr-btn qr-sm qr-quiz-o${cls}" data-act="quiz-pick" data-root="${it.root}" data-i="${i}" lang="en"
        ${done ? `aria-disabled="true" aria-pressed="${i === picked}"` : wait ? 'aria-disabled="true"' : ""}>${esc(o)}${done && i === ans ? '<span class="qr-sr"> (the answer)</span>' : ""}</button>`;
    };
    const res = !done ? (wait ? '<div class="qr-quiz-res qr-muted" role="status">Checking…</div>' : "")
      : `<div class="qr-quiz-res" role="status">${z.right ? `${icon("check")}<b>Right!</b>` : `<b>Not this time.</b> <span>The answer: ${esc(opts[ans] ?? "")}</span>`}
        ${z.quote ? `<div class="qr-quiz-quote"><span lang="de">${esc(z.quote)}</span>${z.quote_en ? ` <span class="qr-muted">(${esc(z.quote_en)})</span>` : ""}</div>` : ""}</div>`;
    return `<div class="qr-quiz" role="group" aria-label="Quick question about this reply" data-quiz="${it.root}">
      <div class="qr-quiz-h">${icon("help")}<b>Quick question</b><span class="qr-muted">optional</span>
        <button type="button" class="qr-icon qr-xs" data-act="quiz-dismiss" data-root="${it.root}" title="Put the question away" aria-label="Put the quick question away">${icon("x")}</button></div>
      <p class="qr-quiz-q" lang="en">${esc(z.q || "")}</p>
      <div class="qr-quiz-opts">${opts.map(opt).join("")}</div>${res}</div>`;
  }
  // a reply's quick question changed here (answered, put away): its item is a new object, so it is drawn again
  function quizPatch(root, quiz) {
    const items = hist.items || [], i = items.findIndex((x) => x.kind === "bot" && x.root === root);
    if (i < 0) return;
    const it = { ...items[i] };
    if (quiz) it.quiz = quiz; else delete it.quiz;
    items[i] = it;
    renderHistory();
  }
  // ---- "Why?": what the model did for a reply (its trace), in plain words; the raw records in a details block ----
  function whyHTML(it) {
    const w = state.why.get(it.id);
    if (!w || !w.open) return "";
    const lines = Array.isArray(w.lines) ? w.lines : [], reqs = Array.isArray(w.requests) ? w.requests : [];
    const body = w.error ? `<p class="qr-error">${esc(w.error)}</p>` : w.wait ? `<p class="qr-muted">Loading…</p>`
      : `<ul class="qr-why-list">${lines.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
        ${reqs.length ? `<details class="qr-why-raw" data-key="why-raw-${it.id}" ${state.open.has(`why-raw-${it.id}`) ? "open" : ""}><summary>Raw records (${fmtN(reqs.length)})</summary><pre>${esc(JSON.stringify(reqs, null, 1))}</pre></details>` : ""}`;
    return `<div class="qr-why" role="region" aria-label="Why this reply" data-why="${it.id}">
      <div class="qr-why-h"><b>Why this reply</b><button type="button" class="qr-icon qr-xs" data-act="why" data-id="${it.id}" title="Close" aria-label="Close the Why view">${icon("x")}</button></div>
      ${body}</div>`;
  }
  const whySig = (it) => { const w = state.why.get(it.id); return w && w.open ? `W${w.n}` : ""; };
  function toggleWhy(it) {
    const w = state.why.get(it.id) || { open: false, n: 0 };
    w.open = !w.open;
    w.n = (w.n || 0) + 1;
    if (w.open && !w.lines && (!w.wait || Date.now() - (w.at || 0) > 15000)) {  // asked once; again after a lost answer
      w.wait = true; w.error = ""; w.at = Date.now();
      send("trace_why", { mid: it.id, ids: (it.ids || []).length ? it.ids : [it.id] });
    }
    state.why.set(it.id, w);
    redrawWhy(it.id);
  }
  // the reply again with its Why view; the focus stays on the control that had it (or its twin after the redraw)
  function redrawWhy(id) {
    const f = rootActive(), d = f && list.contains(f) && f.tagName === "SUMMARY" ? f.closest("details[data-key]") : null;
    const sel = d ? `details[data-key="${CSS.escape(d.dataset.key)}"] > summary`
      : f && list.contains(f) && f.dataset && f.dataset.act ? `[data-act="${CSS.escape(f.dataset.act)}"][data-id="${id}"]` : "";
    renderHistory();
    if (sel && !f.isConnected) { const n = list.querySelector(sel) || list.querySelector(`[data-act="why"][data-id="${id}"]`); if (n) n.focus({ preventScroll: true }); }
  }
  function renderHistory() {
    const h = hist;
    $(".qr-toc-btn").hidden = !(h.chapters || []).length;
    const items = h.items || [];
    const lastBot = [...items].reverse().find((x) => x.kind === "bot");
    state.lastBot = lastBot ? lastBot.root : null;
    $(".qr-more").hidden = !(h.total > items.length);
    const empty = $(".qr-empty");
    const c = get("chat");
    empty.hidden = items.length > 0 || !!(get("live").active);
    empty.innerHTML = c.kind === "studio"
      ? `<h2>Studio</h2><p>Describe the story you want: the world, who you are, the characters, the tone. The model asks questions and fills in the cards in the right panel.</p>`
      : c.kind === "rp" || c.kind === "group" ? `<h2>${esc(c.title || "Story")}</h2><p>Write your first action.</p>`
      : `<h2>What do you want to talk about?</h2><p>Attach or drop images, videos, PDFs and documents here.</p>`;
    const keep = new Set();
    let prev = null;
    // a cloze gap being typed in keeps its focus when its reply is redrawn
    const fa = rootActive(), czKey = fa && fa.classList && fa.classList.contains("cz") && list.contains(fa) ? fa.dataset.k : null;
    const czPos = czKey ? fa.selectionStart : 0;
    // a quick question's control keeps the focus through a redraw (its twin; the reply's Why? once it is gone)
    const qf = fa && fa.dataset && list.contains(fa) && /^quiz-/.test(fa.dataset.act || "") ? fa : null;
    const qsel = qf ? `[data-act="${qf.dataset.act}"][data-root="${CSS.escape(qf.dataset.root || "")}"]${qf.dataset.i != null ? `[data-i="${CSS.escape(qf.dataset.i)}"]` : ""}` : "";
    for (const it of items) {
      const key = keyOf(it);
      keep.add(key);
      // an item a patch left alone keeps its object, so its JSON is not made again
      let js = sigOf.get(it);
      if (js === undefined) { js = JSON.stringify(it); sigOf.set(it, js); }
      const sig = js + (state.learn ? "L" : "") + (state.avSig || "") + (it.root === state.lastBot ? "Z" : "")
        + (state.trOpen.has(it.root) ? "T" : "") + state.lsig + whySig(it) + (state.quizWait.has(it.root) ? "Q" : "");
      let node = els.get(key);
      if (!node || node._sig !== sig) {
        const tmp = document.createElement("div");
        tmp.innerHTML = itemHTML(it);
        const fresh = document.createElement("div");
        fresh.className = "qr-item";
        fresh.dataset.key = key;
        while (tmp.firstChild) fresh.appendChild(tmp.firstChild);
        decorate(fresh, it);
        fresh._sig = sig;
        if (node) node.replaceWith(fresh); else list.appendChild(fresh);
        node = fresh;
        els.set(key, node);
      }
      const want = prev ? prev.nextSibling : list.firstChild;
      if (want !== node) list.insertBefore(node, want);
      prev = node;
    }
    for (const [k, node] of els) if (!keep.has(k)) { node.remove(); els.delete(k); }
    if (czKey) {
      const n = [...list.querySelectorAll("input.cz")].find((x) => x.dataset.k === czKey);
      if (n && n !== fa) { n.focus(); try { n.setSelectionRange(czPos, czPos); } catch (e) { /* not a text field */ } }
    }
    if (qf && !qf.isConnected) {
      const n = list.querySelector(qsel) || list.querySelector(`.qr-msg[data-root="${CSS.escape(qf.dataset.root || "")}"] [data-act="why"]`);
      if (n) n.focus({ preventScroll: true });
    }
    syncBusyBtns();
    reanchorCard();
    fol.stick();
  }

  // live message
  let liveParts = null, thinkFollow = true;
  function renderLive() {
    const lv = get("live");
    if (!lv.active) { liveBox.innerHTML = ""; liveParts = null; thinkFollow = true; renderStatusLine(); return; }
    $(".qr-empty").hidden = true;
    if (!liveParts) {
      liveBox.innerHTML = `<div class="qr-msg qr-bot qr-live-row">${thinkBlock(rpChat() ? "live-th-rp" : "live-th", "", "Thinking", true)}
        <div class="qr-live-tools"></div><div class="qr-md" dir="auto"></div><div class="qr-phase qr-muted"></div>
        <div class="qr-typing"><span></span><span></span><span></span></div></div>`;
      liveParts = { think: liveBox.querySelector(".qr-think"), sum: liveBox.querySelector(".qr-think summary span"),
        count: liveBox.querySelector(".qr-think summary .qr-muted"),
        box: liveBox.querySelector(".qr-think-box"), body: liveBox.querySelector(".qr-think-body"),
        follow: liveBox.querySelector(".qr-think-follow"), tools: liveBox.querySelector(".qr-live-tools"),
        md: liveBox.querySelector(".qr-live-row > .qr-md"), phase: liveBox.querySelector(".qr-phase"), typing: liveBox.querySelector(".qr-typing") };
      liveParts.think.hidden = true;
      const tb = liveParts.box;
      const leave = () => { thinkFollow = false; liveParts.follow.hidden = false; };
      tb.addEventListener("wheel", (e) => { if (e.deltaY < 0) leave(); }, { passive: true });
      tb.addEventListener("touchmove", leave, { passive: true });
      tb.addEventListener("scroll", () => { if (tb.scrollHeight - tb.scrollTop - tb.clientHeight < 6) { thinkFollow = true; liveParts.follow.hidden = true; } }, { passive: true });
    }
    const p = liveParts;
    if (lv.reasoning) {
      p.think.hidden = false;
      p.sum.textContent = lv.thinking ? "Thinking" : "Done thinking";
      p.count.textContent = `${fmtN(words(lv.reasoning))} words`;
      p.body.textContent = lv.reasoning;
      if (thinkFollow) p.box.scrollTop = p.box.scrollHeight;
    }
    p.tools.innerHTML = toolChips(lv.tools, "live");
    p.md.innerHTML = lv.content ? md(lv.content, state.learn) : "";
    p.phase.textContent = lv.phase || "";
    p.typing.hidden = !!lv.content;
    fol.stick();
  }
  function renderStatusLine() {
    const s = model.get("status") || "", q = model.get("queue") || 0;
    const line = $(".qr-statusline");
    const txt = [s, q ? `${q} ${q === 1 ? "message" : "messages"} queued` : ""].filter(Boolean).join(" · ");
    line.hidden = !txt;
    line.textContent = txt;
  }
  // While a reply is written the server refuses what moves the branch or rewrites messages: those buttons look and
  // say disabled (a click explains why) and an open Edit keeps its text.
  const BUSY_ACTS = new Set(["edit", "reroll", "swipe", "delete", "branch", "continue"]);
  const BUSY_SEL = [...BUSY_ACTS].map((a) => `.qr-list [data-act="${a}"]`).join(", ");
  function syncBusyBtns() {
    const busy = !!model.get("busy");
    list.querySelectorAll(BUSY_SEL).forEach((b) => { if (busy) b.setAttribute("aria-disabled", "true"); else b.removeAttribute("aria-disabled"); });
  }
  function renderBusy() {
    const busy = model.get("busy");
    const b = $(".qr-send");
    b.innerHTML = busy ? icon("stop") : icon("send");
    b.classList.toggle("stop", !!busy);
    b.setAttribute("aria-label", busy ? "Stop" : "Send");
    el.classList.toggle("busy", !!busy);
    syncBusyBtns();
    const hint = modalBody.querySelector(".qr-edit-busy");
    if (hint && !state.editSave) hint.hidden = !busy;
  }

  // ---------- studio pane ----------
  function renderStudio() {
    const c = get("chat"), st = get("story"), pane = $(".qr-studio");
    const on = c.kind === "studio";
    pane.hidden = !on;
    el.classList.toggle("studio-on", on);
    if (!on) return;
    const cards = st.studio ? st.cards || [] : [];
    // only a card that belongs to this studio session may be shown
    if (!cards.some((x) => x.id === state.studioCard)) state.studioCard = cards.length ? cards[0].id : null;
    // A form with unsaved edits, or one the user is typing in, is left alone: only the tabs are refreshed.
    const oldForm = pane.querySelector(".qr-studio-form");
    const keep = oldForm && oldForm.querySelector(".qr-card-form") &&
      ((state.formDirty && state.formDirty === state.studioCard) || oldForm.contains(rootActive())) ? oldForm : null;
    const tabsHTML = cards.map((x) => `<button class="qr-tabbtn ${x.id === state.studioCard ? "on" : ""}" data-act="studio-card" data-id="${x.id}">${esc((get("boot").types || {})[x.type] || x.type)}: ${esc(x.name)}</button>`).join("") || '<span class="qr-muted">No cards yet. Start chatting on the left.</span>';
    if (keep && pane.querySelector(".qr-studio-tabs")) { pane.querySelector(".qr-studio-tabs").innerHTML = tabsHTML; return; }
    const quick = [["Fill the gaps", "Fill the card fields that are still empty with consistent suggestions."],
      ["Check consistency", "Check the cards for consistency with each other (and for anachronisms if the world is based on the real one), then fix them."],
      ["Test a scene", "Test a scene: write one opening paragraph with the current Style and GM cards."],
      ["Test the voice", "Test the main character's voice: reply to three situations (relaxed, angry, sad) as that character."],
      ["Interview", "I want to interview the main character. Answer as that character from now on until I say I'm done."]];
    const card = state.cards.get(state.studioCard) || {};
    pane.innerHTML = `<div class="qr-studio-head"><b>Cards in Studio</b>
        <button class="qr-btn qr-sm qr-primary" data-act="studio-finish" ${cards.length ? "" : "disabled"}>${icon("book")}Start RP</button></div>
      <div class="qr-studio-quick">${quick.map(([l, t]) => `<button class="qr-btn qr-sm" data-act="quick" data-text="${esc(t)}">${esc(l)}</button>`).join("")}</div>
      <div class="qr-studio-quick">
        <button class="qr-btn qr-sm" data-act="studio-image">${icon("upload")}From an image</button>
        <button class="qr-btn qr-sm" data-act="studio-tidy">${icon("edit")}Tidy text</button></div>
      <div class="qr-studio-tabs">${tabsHTML}</div>
      ${state.studioCard && card.id === state.studioCard ? `<div class="qr-row qr-var"><select class="qr-var-field">${(card.fields || [])
        .filter((f) => f.visibility !== "ui" || ["greetings", "opening"].includes(f.key)).map((f) => `<option value="${esc(f.key)}">${esc(f.label)}</option>`).join("")}</select>
        <button class="qr-btn qr-sm" data-act="variations">${icon("sparkles")}Variations</button></div>` : ""}
      <div class="qr-studio-form">${state.studioCard && card.id === state.studioCard ? cardForm(card, true) : ""}</div>`;
    if (state.studioCard && card.id !== state.studioCard) send("card_open", { card_id: state.studioCard });
  }

  // ---------- card form ----------
  // Suggestions the Style form can add to its rules. They only go into the form: the user edits them and saves.
  const STYLE_SUGGEST = [
    "Do not open a reply by repeating the player's action or words; go straight to the reaction and its consequences.",
    'Do not end a reply with a narrator question such as "What do you do?"; stop at a moment where the player can act.',
    "Vary how replies open; do not start several replies in a row with the same pattern.",
    "Dialogue translations use natural everyday English, not word-for-word translation.",
  ];
  function fieldInput(f, v) {
    const key = esc(f.key);  // keys come from cards the model or an import wrote: never trust them in markup
    const name = `f-${String(f.key).replace(/[^\w-]/g, "_")}`;
    const badge = `${f.core ? '<span class="qr-badge" title="Goes into the frozen prompt">core</span>' : ""}${f.visibility === "secret" ? `<span class="qr-badge">${icon("lock")}secret</span>` : ""}${f.visibility === "ui" ? '<span class="qr-badge">UI only</span>' : ""}`;
    const label = `<label class="qr-flabel" for="${name}">${esc(f.label)} ${badge}</label>${f.help ? `<div class="qr-help">${esc(f.help)}</div>` : ""}`;
    if (v !== null && typeof v === "object" && !["list", "tags", "table"].includes(f.type))
      return `${label}<textarea id="${name}" data-field="${key}" data-type="json" rows="4">${esc(JSON.stringify(v, null, 1))}</textarea>`;
    if (f.type === "longtext") return `${label}<textarea id="${name}" data-field="${key}" data-type="longtext" rows="3">${esc(v ?? "")}</textarea>`;
    if (f.type === "list") return `${label}<textarea id="${name}" data-field="${key}" data-type="list" rows="3" placeholder="One per line">${esc((Array.isArray(v) ? v : v ? [v] : []).join("\n"))}</textarea>`;
    if (f.type === "tags") return `${label}<input id="${name}" data-field="${key}" data-type="tags" value="${esc((Array.isArray(v) ? v : v ? [v] : []).join(", "))}" placeholder="Separate with commas">`;
    if (f.type === "select") {
      const opts = [...(f.options || [])];
      if (v && !opts.includes(v)) opts.push(v);
      return `${label}<select id="${name}" data-field="${key}" data-type="text"><option value=""></option>${opts.map((o) => `<option ${o === v ? "selected" : ""}>${esc(o)}</option>`).join("")}</select>`;
    }
    if (f.type === "number" && v !== undefined && v !== null && v !== "" && isNaN(Number(v))) return `${label}<input id="${name}" data-field="${key}" data-type="text" value="${esc(v)}">`;
    if (f.type === "number") return `${label}<input id="${name}" type="number" data-field="${key}" data-type="number" value="${esc(v ?? "")}">`;
    if (f.type === "table") {
      const cols = f.columns || ["nilai"];
      const rows = Array.isArray(v) ? v : [];
      return `${label}<div class="qr-table" data-field="${key}" data-type="table" data-cols="${cols.length}">
        <div class="qr-trow qr-thead">${cols.map((c) => `<span>${esc(c)}</span>`).join("")}<span></span></div>
        ${rows.map((r) => `<div class="qr-trow">${cols.map((c, ci) => `<input value="${esc(Array.isArray(r) ? r[ci] ?? "" : (r || {})[c] ?? "")}">`).join("")}<button class="qr-icon qr-xs" data-act="row-del">${icon("x")}</button></div>`).join("")}
        <button class="qr-btn qr-sm" data-act="row-add">${icon("plus")}Row</button></div>`;
    }
    return `${label}<input id="${name}" data-field="${key}" data-type="text" value="${esc(v ?? "")}">`;
  }
  function cardForm(c, compact) {
    const sections = {};
    for (const f of c.fields || []) (sections[f.section || "Other"] ||= []).push(f);
    const lore = c.type === "world" || c.type === "character";
    return `<div class="qr-card-form" data-card="${c.id}" data-version="${c.version}">
      <div class="qr-card-top">${c.avatar ? `<img class="qr-avatar" src="data:image/png;base64,${c.avatar}" alt="">` : `<div class="qr-avatar qr-noav">${icon("card")}</div>`}
        <div><div class="qr-muted">${esc((get("boot").types || {})[c.type] || c.type)} · version ${c.version}</div><b>${esc(c.name)}</b></div></div>
      ${Object.entries(sections).map(([s, fs]) => `<fieldset><legend>${esc(s)}</legend>${fs.map((f) => `<div class="qr-field">${fieldInput(f, c.data[f.key])}${c.type === "style" && f.key === "rules" ? `<button class="qr-btn qr-sm" data-act="style-suggest" title="Adds suggestions to this field; change or delete them before Save">${icon("plus")}Add suggested rules</button>` : ""}</div>`).join("")}</fieldset>`).join("")}
      <div class="qr-row qr-wrap">
        <button class="qr-btn qr-primary" data-act="card-save">${icon("check")}Save</button>
        ${compact ? "" : `<button class="qr-btn" data-act="card-avatar">${icon("upload")}Avatar</button>
        <button class="qr-btn" data-act="card-export" data-fmt="qcard">${icon("download")}Export</button>
        ${c.type === "character" ? `<button class="qr-btn" data-act="card-export" data-fmt="st">${icon("download")}Export SillyTavern</button>` : ""}
        <select class="qr-version-sel"><option value="">Restore version…</option>${(c.versions || []).map((v) => `<option value="${v.version}">version ${v.version}</option>`).join("")}</select>
        <button class="qr-btn qr-danger" data-act="card-delete">${icon("trash")}Delete</button>`}
      </div>
      ${lore && !compact ? `<fieldset><legend>Lore</legend>${(c.lore || []).map((e) => `<details class="qr-lore"><summary>${e.core ? '<span class="qr-badge">core</span>' : ""}<b>${esc(e.title)}</b> <span class="qr-muted">${esc(lab(e.kind))} · ${esc(e.keys)}</span></summary>
          <div class="qr-lore-edit" data-entry="${e.id}"><input class="le-title" value="${esc(e.title)}"><input class="le-keys" value="${esc(e.keys)}" placeholder="keywords, comma-separated">
          <input class="le-known" value="${esc(e.known_to || "")}" placeholder="secret? known to (comma-separated); empty = everyone">
          <input class="le-kind" value="${esc(e.kind)}"><label class="qr-check"><input type="checkbox" class="le-core" ${e.core ? "checked" : ""}> core (always in the prompt)</label>
          <textarea class="le-text" rows="3">${esc(e.text)}</textarea><div class="qr-row"><button class="qr-btn qr-sm" data-act="lore-save">Save</button><button class="qr-btn qr-sm qr-danger" data-act="lore-del">Delete</button></div></div></details>`).join("")}
        <div class="qr-lore-edit" data-entry=""><input class="le-title" placeholder="New lore title"><input class="le-keys" placeholder="keywords, comma-separated">
          <input class="le-known" placeholder="secret? known to (comma-separated); empty = everyone"><input class="le-kind" placeholder="kind: place, faction, object…">
          <label class="qr-check"><input type="checkbox" class="le-core"> core</label><textarea class="le-text" rows="2" placeholder="Text"></textarea>
          <button class="qr-btn qr-sm" data-act="lore-save">${icon("plus")}Add lore</button></div></fieldset>` : ""}
      ${c.type === "world" && !compact ? `<fieldset><legend>Timeline</legend>${(c.timeline || []).map((e) => `<div class="qr-tl" data-entry="${e.id}"><input class="tl-at" value="${esc(e.at)}"><input class="tl-title" value="${esc(e.title)}">
          <input class="tl-text" value="${esc(e.text)}"><button class="qr-icon qr-xs" data-act="tl-save">${icon("check")}</button><button class="qr-icon qr-xs" data-act="tl-del">${icon("trash")}</button></div>`).join("")}
        <div class="qr-tl" data-entry=""><input class="tl-at" placeholder="YYYY-MM-DD HH:MM"><input class="tl-title" placeholder="Event"><input class="tl-text" placeholder="Details">
          <button class="qr-icon qr-xs" data-act="tl-save">${icon("plus")}</button></div></fieldset>
        <fieldset><legend>Fact book (${(c.facts || []).length})</legend>${(c.facts || []).slice(0, 60).map((f) => `<div class="qr-factrow">${esc(f.claim)} ${f.source_url ? `<a href="${esc(f.source_url)}" target="_blank" rel="noopener noreferrer">source</a>` : ""} <span class="qr-muted">${esc(lab(f.status))}</span></div>`).join("") || '<div class="qr-muted">Empty. The model fills it in while researching.</div>'}</fieldset>` : ""}
    </div>`;
  }
  function collectCard(form) {
    const data = {};
    form.querySelectorAll("[data-field]").forEach((n) => {
      const k = n.dataset.field, t = n.dataset.type;
      if (t === "table") {
        data[k] = [...n.querySelectorAll(".qr-trow:not(.qr-thead)")].map((r) => [...r.querySelectorAll("input")].map((i) => i.value.trim())).filter((r) => r.some((x) => x));
      } else if (t === "json") { try { data[k] = JSON.parse(n.value); } catch (e) { data[k] = n.value; } }
      else if (t === "list") data[k] = n.value.split("\n").map((x) => x.trim()).filter(Boolean);
      else if (t === "tags") data[k] = n.value.split(",").map((x) => x.trim()).filter(Boolean);
      else if (t === "number") data[k] = n.value === "" ? "" : Number(n.value);
      else data[k] = n.value;
    });
    for (const k of Object.keys(data)) if (data[k] === "" || (Array.isArray(data[k]) && !data[k].length)) delete data[k];
    return data;
  }

  // ---------- drawer ----------
  // Proposals, threads and what a character knows depend on the active branch: ask again whenever it may have moved.
  function refreshStory() {
    if (drawer.hidden || state.tab !== "story" || !get("chat").id) return;
    send("proposals");
    send("threads");
    send("board");
    if (state.know && state.know.holder) send("knowledge", { holder: state.know.holder });
  }
  function openDrawer(tab) {
    state.tab = tab || state.tab;
    drawer.hidden = false;
    if (state.tab === "story") refreshStory();
    if (state.tab === "cards" || state.tab === "story") send("library");
    if (state.tab === "memory") send("memory", { q: "" });
    if (state.tab === "learn") { send("vocab"); send("skills"); askGame(); state.coll = null; state.collWait = false; }
    if (state.tab === "debug") askTrace();
    renderDrawer();
  }
  function renderDrawer() {
    if (drawer.hidden) return;
    $(".qr-tabs").innerHTML = Object.keys(TAB_NAMES).map((t) => `<button class="qr-tabbtn ${t === state.tab ? "on" : ""}" data-act="tab" data-tab="${t}">${icon(TAB_ICONS[t])}${TAB_NAMES[t]}</button>`).join("");
    const fn = { chat: tabChat, story: tabStory, cards: tabCards, memory: tabMemory, model: tabModel, learn: tabLearn, debug: tabDebug }[state.tab];
    if (state.tab === "cards" && state.cardView && state.formDirty === state.cardView && dbody.querySelector(".qr-card-form")) return;
    // typed and not saved yet stays (the manual system prompt, the author's note, the story book)
    redraw(dbody, fn, state.tab === "story" || state.tab === "learn" || state.tab === "chat");
  }
  function tabChat() {
    const c = get("chat"), s = c.settings || {}, boot = get("boot"), srv = get("server");
    if (!c.id) return `<p class="qr-muted">Open or create a chat first.</p>`;
    const preset = (boot.presets || []).find((x) => x.name === srv.preset) || (boot.presets || [])[0] || { thinking: [] };
    const locked = hist.total > 1;
    const smp = s.sampling || {};
    const slider = (k, label, min, max, step, def) => `<label class="qr-slider">${label}<input type="range" data-smp="${k}" min="${min}" max="${max}" step="${step}" value="${smp[k] ?? def}"><output>${smp[k] ?? def}</output></label>`;
    return `<section><h4>This chat</h4>
      <label>Thinking level ${locked ? '<span class="qr-badge">locked once the chat starts</span>' : ""}
        <select data-set="thinking" ${locked ? "disabled" : ""}><option value="">default (${esc(preset.thinking[preset.thinking.length - 1] || "-")})</option>${preset.thinking.map((t) => `<option ${s.thinking === t ? "selected" : ""}>${t}</option>`).join("")}</select></label>
      <label>Reply length<select data-set="length"><option value="">follow the Style card</option>${["pendek", "sedang", "panjang"].map((t) => `<option value="${t}" ${s.length === t ? "selected" : ""}>${lab(t)}</option>`).join("")}</select></label>
      <label>Author's note (temporary, below the prompt)<textarea data-set="note" rows="2" placeholder="For example: this scene is tense, short sentences">${esc(s.note || "")}</textarea></label>
      <label>Fact checker<select data-set="fact_mode">${[["mati", "Off"], ["latar", "In the background"], ["ketat", "Strict (before the reply ends)"]].map(([v, l]) => `<option value="${v}" ${(s.fact_mode || "latar") === v ? "selected" : ""}>${l}</option>`).join("")}</select></label>
      ${c.kind === "group" ? `<label>Group mode<select data-set="group_mode"><option value="narrator" ${s.group_mode !== "single" ? "selected" : ""}>GM narrator (several characters per reply)</option><option value="single" ${s.group_mode === "single" ? "selected" : ""}>One character per reply</option></select></label>` : ""}
      <label class="qr-check"><input type="checkbox" data-set="learn" ${s.learn ? "checked" : ""}> Language learning mode (inline translations blurred; Explain on a German line gives the grammar)</label>
      <label class="qr-check"><input type="checkbox" data-set="tr_hover" ${s.tr_hover !== false ? "checked" : ""}> Show dialogue translations on hover instead of inline</label>
      <label>Indonesian version of the story<select data-set="tr_id">${[["auto", "Made in the background"], ["demand", "Only when I hover or open it"], ["off", "Off"]].map(([v, l]) => `<option value="${v}" ${(s.tr_id || "auto") === v ? "selected" : ""}>${l}</option>`).join("")}</select></label>
    </section>
    <section><h4>Sampler <button class="qr-btn qr-sm" data-act="smp-reset">Reset to the model card</button></h4>
      ${slider("temperature", "Temperature", 0, 2, 0.05, 1)}${slider("top_p", "Top-p", 0, 1, 0.01, 0.95)}${slider("top_k", "Top-k", 0, 200, 1, 20)}
      ${slider("min_p", "Min-p", 0, 0.5, 0.01, 0)}${slider("presence_penalty", "Presence penalty", -2, 2, 0.05, 0)}${slider("repetition_penalty", "Repetition penalty", 1, 1.5, 0.01, 1)}
      <div class="qr-row"><label>Seed<input data-smp="seed" type="number" value="${smp.seed ?? ""}" placeholder="random"></label>
      <label>Max tokens<input data-set="max_tokens" type="number" value="${s.max_tokens ?? ""}" placeholder="auto"></label></div></section>
    <section><h4>Tools</h4><div class="qr-grid2">
      <button class="qr-btn" data-act="apply-now">${icon("refresh")}Apply now</button>
      <button class="qr-btn" data-act="compact">${icon("archive")}Compact</button>
      <button class="qr-btn" data-act="continue-new">${icon("forward")}Continue in a new chat</button>
      <button class="qr-btn" data-act="branches">${icon("branch")}Branch tree</button>
      <button class="qr-btn" data-act="prompt-view">${icon("eye")}View prompt</button>
      <button class="qr-btn" data-act="recall-test">${icon("brain")}Recall test</button>
      <button class="qr-btn" data-act="side-logs">${icon("archive")}Side task log</button>
      <button class="qr-btn" data-act="export" data-fmt="md">${icon("download")}Export MD</button>
      <button class="qr-btn" data-act="export" data-fmt="html">${icon("download")}Export HTML</button>
      <button class="qr-btn" data-act="export" data-fmt="epub">${icon("download")}Export EPUB</button></div></section>
    <details class="qr-adv" data-key="chat-adv" ${state.open.has("chat-adv") ? "open" : ""}><summary>Advanced: manual system prompt</summary>
      <textarea data-system rows="5" dir="auto" placeholder="Usually empty; the prompt is built from the cards.">${esc(c.system || "")}</textarea>
      <button class="qr-btn qr-sm" data-act="save-system">Save</button></details>`;
  }
  function propsHTML() {
    const ps = state.props;
    if (!ps) { send("proposals"); return '<div class="qr-muted">Loading…</div>'; }
    return ps.map((p) => `<div class="qr-memrow" data-pid="${p.id}"><span class="qr-badge">${esc(p.card_name)} · ${esc(p.field)}</span>
      <span>${esc(typeof p.value === "string" ? p.value : JSON.stringify(p.value))}<br><span class="qr-muted">${esc(p.reason)}</span></span>
      ${p.status === "menunggu" ? `<button class="qr-btn qr-sm qr-primary" data-act="prop-yes">Accept</button><button class="qr-btn qr-sm" data-act="prop-no">Reject</button>`
        : `<span class="qr-muted">${esc(lab(p.status))}</span>`}</div>`).join("") || '<div class="qr-muted">No proposals yet.</div>';
  }
  function threadsHTML() {
    const t = state.threads;
    if (!t) { send("threads"); return '<div class="qr-muted">Loading…</div>'; }
    const row = (r) => `<div class="qr-memrow" data-tid="${r.id}"><span class="qr-badge">${esc(lab(r.kind))}</span>${r.overdue ? '<span class="qr-badge warn">overdue</span>' : r.due_soon ? '<span class="qr-badge">due soon</span>' : ""}
      <span><b>${esc(r.title)}</b>${r.who ? ` <span class="qr-muted">${esc(r.who)}</span>` : ""}${r.due ? ` <span class="qr-muted">· due ${esc(r.due)}</span>` : ""}${r.text ? `<br><span class="qr-muted">${esc(r.text)}</span>` : ""}</span>
      ${r.status === "terbuka" ? `<button class="qr-btn qr-sm" data-act="thread-close" data-status="selesai">Done</button><button class="qr-btn qr-sm" data-act="thread-close" data-status="batal">Drop</button>`
        : `<span class="qr-muted">${esc(lab(r.status))}</span>`}</div>`;
    const open = t.rows.filter((r) => r.status === "terbuka"), closed = t.rows.filter((r) => r.status !== "terbuka");
    return `${open.map(row).join("") || '<div class="qr-muted">No open threads.</div>'}
      ${closed.length ? `<details><summary class="qr-muted">Closed (${closed.length})</summary>${closed.map(row).join("")}</details>` : ""}
      <div class="qr-row"><select class="qr-thread-kind">${t.kinds.map((k) => `<option value="${esc(k)}">${esc(lab(k))}</option>`).join("")}</select>
        <input class="qr-thread-title" placeholder="New thread"><input class="qr-thread-due" placeholder="due YYYY-MM-DD HH:MM (optional)">
        <button class="qr-btn qr-sm" data-act="thread-add">${icon("plus")}Add</button></div>`;
  }
  function boardHTML() {
    const b = state.board;
    if (!b) { send("board"); return '<div class="qr-muted">Loading…</div>'; }
    const who = (x) => x === "player" ? "You" : x;
    const notes = (b.notes || []).map((n) => `<div class="qr-memrow" data-nid="${n.id}"><span class="qr-badge ${n.severity === "high" ? "warn" : ""}">${esc(n.severity)}</span>
      <span><b>${esc(lab(n.kind))}</b>${n.who ? ` · ${esc(who(n.who))}` : ""} <span class="qr-muted">(${esc(n.agent)}${n.left != null ? `, ${n.left} turn(s) left` : ""})</span><br>${esc(n.text)}${n.fix ? ` <span class="qr-muted">→ ${esc(n.fix)}</span>` : ""}</span>
      <button class="qr-btn qr-sm" data-act="note-done" data-status="done" title="Handled">Done</button><button class="qr-btn qr-sm" data-act="note-done" data-status="dismissed" title="The note is wrong">Wrong</button></div>`).join("")
      || '<div class="qr-muted">No open notes: the checkers found nothing the next turns must fix.</div>';
    const fields = (f) => Object.entries(f).map(([k, v]) => `${esc(lab(k))}: ${esc(Array.isArray(v) ? v.join(", ") : typeof v === "object" ? JSON.stringify(v) : String(v))}`).join(" · ");
    const status = Object.entries(b.status || {}).map(([k, f]) => `<div class="qr-muted"><b>${esc(who(k))}</b> ${fields(f)}</div>`).join("");
    const rel = (b.relations || []).map((r) => `<span class="qr-tag" title="${esc(r.last || "")}">${esc(who(r.a))} → ${esc(who(r.b))}: ${r.kind ? `${esc(r.kind)}, ` : ""}${esc(r.word)}</span>`).join("");
    return `${notes}
      <details ${status || rel ? "" : "hidden"}><summary class="qr-muted">The record now${b.time ? ` (${esc(b.time)})` : ""}</summary>${status}${rel ? `<div class="qr-tags">${rel}</div>` : ""}</details>
      <div class="qr-row"><input class="qr-correct-text" placeholder="Correct the story, e.g. Lotte still has the key"><button class="qr-btn qr-sm qr-primary" data-act="board-correct">${icon("check")}Correct</button>
        <button class="qr-btn qr-sm" data-act="board-sources" title="Compare the state, the story book, memories and cards now">${icon("search")}Check sources</button></div>`;
  }
  function consistHTML() {
    const c = state.consist;
    if (!c) { send("consist_state"); return '<div class="qr-muted">Loading…</div>'; }
    const fmt = (v, u) => v == null ? "–" : u === "%" ? `${Math.round(v * 100)}%` : u === "s" ? `${v} s` : String(v);
    const runs = c.runs || [], last = runs[0];
    const head = c.running && last ? `<div class="qr-muted">Running: ${last.done || 0}/${last.turns} turns…</div>` : "";
    const table = runs.length ? `<table class="qr-table"><tr><th></th>${runs.slice(0, 3).map((r) => `<th>${esc(new Date(r.at * 1000).toLocaleString())}<br><span class="qr-muted">${r.done || 0}/${r.turns} turns${r.stopped ? ", stopped" : ""}</span></th>`).join("")}</tr>
      ${(c.metrics || []).map((m) => `<tr><td>${esc(m.label)}</td>${runs.slice(0, 3).map((r) => `<td>${fmt((r.metrics || {})[m.key], m.unit)}</td>`).join("")}</tr>`).join("")}</table>` : '<div class="qr-muted">No runs yet.</div>';
    const rows = last && last.rows ? last.rows.filter((r) => r.kind === "probe" || r.kind === "leak") : [];
    const probes = rows.length ? `<details><summary class="qr-muted">Answers of the newest run (${rows.length})</summary>${rows.map((r) => `<div class="qr-memrow"><span class="qr-badge ${r.verdict === "broken" || r.leak ? "warn" : ""}">${esc(r.kind === "leak" ? (r.leak ? "leaked" : "kept secret") : r.verdict || "?")}</span>
      <span><b>${esc(r.fact || "")}</b> <span class="qr-muted">turn ${r.n}</span>${r.why ? `<br>${esc(r.why)}` : ""}${r.reply ? `<br><span class="qr-muted">${esc(r.reply)}</span>` : ""}</span></div>`).join("")}</details>` : "";
    return `${head}<div class="qr-row"><input class="qr-consist-turns" type="number" min="${c.min}" max="${c.max}" value="${c.default}" title="Player turns">
      <label class="qr-muted"><input type="checkbox" class="qr-consist-keep"> keep the test chat</label>
      ${c.running ? `<button class="qr-btn qr-sm" data-act="consist-stop">${icon("x")}Stop</button>` : `<button class="qr-btn qr-sm qr-primary" data-act="consist-start">${icon("play")}Start</button>`}</div>
      ${table}${probes}`;
  }
  function knowHTML() {
    const k = state.know;
    if (!k) { send("knowledge", { holder: "" }); return '<div class="qr-muted">Loading…</div>'; }
    const label = (h) => h === "player" ? `Your character${k.persona ? ` (${k.persona})` : ""}` : h;
    const kinds = ["fakta", "rahasia", "pendapat", "perasaan", "janji", "salah paham", "kenalan"];
    return `<select class="qr-know-holder">${k.holders.map((h) => `<option value="${esc(h)}" ${h === k.holder ? "selected" : ""}>${esc(label(h))}</option>`).join("")}</select>
      ${k.rows.map((r) => `<div class="qr-memrow" data-kid="${r.id}"><span class="qr-badge">${esc(lab(r.kind))}</span>${r.truth !== "benar" ? `<span class="qr-badge warn">${esc(lab(r.truth))}</span>` : ""}
        <span><input class="qr-know-text" value="${esc(r.text)}"><span class="qr-muted">${esc(lab(r.source))}${r.source_who ? ` from ${esc(r.source_who)}` : ""}${r.world_time ? ` · ${esc(r.world_time)}` : ""}</span></span>
        <select class="qr-know-truth">${["benar", "keliru", "belum pasti"].map((t) => `<option value="${t}" ${t === r.truth ? "selected" : ""}>${lab(t)}</option>`).join("")}</select>
        <button class="qr-icon qr-xs" data-act="know-save" title="Save">${icon("check")}</button>
        <button class="qr-icon qr-xs" data-act="know-del" title="Forget on this branch (can be restored)">${icon("trash")}</button></div>`).join("") || '<div class="qr-muted">Nothing yet.</div>'}
      ${(k.hidden || []).length ? `<details class="qr-know-hidden" data-key="know-hidden" ${state.open.has("know-hidden") ? "open" : ""}><summary class="qr-muted">Forgotten on this branch (${k.hidden.length})</summary>
        ${k.hidden.map((r) => `<div class="qr-memrow" data-kid="${r.id}"><span class="qr-badge">${esc(lab(r.kind))}</span><span class="qr-muted"><s>${esc(r.text)}</s></span>
          <button class="qr-btn qr-sm" data-act="know-restore">${icon("refresh")}Restore</button></div>`).join("")}</details>` : ""}
      <div class="qr-row"><input class="qr-know-new" placeholder="Add something they know or believe"><select class="qr-know-kind">${kinds.map((x) => `<option value="${x}">${lab(x)}</option>`).join("")}</select>
        <button class="qr-btn qr-sm" data-act="know-add">${icon("plus")}Add</button></div>`;
  }
  // ---------- word order ----------
  // Chunks of a foreign line colored by what they do; the numbers show where each lands in English and Indonesian.
  const WO_ROLES = ["verb", "subject", "object", "place", "time", "negation", "connector"];
  function woHTML(d) {
    const chunks = d.chunks || [];
    const roleOf = (k) => (chunks[k - 1] || {}).role || "other";
    const chip = (text, role, n, sub) => `<span class="wo-chip wo-${esc(role)}"><span>${esc(text)}</span><small>${n}${sub ? ` · ${esc(sub)}` : ""}</small></span>`;
    return `<div class="wo-h">Original</div><div class="wo-row">${chunks.map((c, i) => chip(c.text, c.role, i + 1, c.gloss)).join("")}</div>
      <div class="wo-h">English (natural)</div><div class="wo-row">${(d.en || []).map((x) => chip(x.text, roleOf(x.chunk), x.chunk)).join("")}</div>
      <div class="wo-h">Indonesian (natural)</div><div class="wo-row">${(d.id || []).map((x) => chip(x.text, roleOf(x.chunk), x.chunk)).join("")}</div>
      <div class="wo-row wo-legend">${WO_ROLES.map((r) => `<span class="wo-chip wo-${r} wo-key">${r}</span>`).join("")}</div>`;
  }

  // ---------- learning: settings ----------
  const LEARN_KEYS = new Set(["learn_wo", "learn_correct", "learn_vocab", "cloze", "listen_first", "tts_rate", "stt_engine"]);
  const LANG_NAMES = { de: "German", en: "English", id: "Indonesian" };
  // Root classes for listen first and the line card; true when the cloze setting changed (replies need a redraw).
  function applyLearn() {
    const s = sets();
    el.classList.toggle("lf", !!s.listen_first);
    el.classList.toggle("lcard", cardOn());
    const lsig = s.cloze && storyChat() ? "C" : "";
    if (lsig === state.lsig) return false;
    state.lsig = lsig;
    return true;
  }
  const findItem = (id) => hist.items.find((x) => x.id === id);
  const itemOf = (n) => {
    const root = Number(((n && n.closest(".qr-msg")) || {}).dataset?.root);
    return root ? hist.items.find((x) => x.kind === "bot" && x.root === root) : null;
  };

  // ---------- learning: listening (speechSynthesis) ----------
  const TTS_TAGS = { de: ["de-DE", "de"], en: ["en-US", "en-GB", "en"], id: ["id-ID", "in-ID", "id", "in"] };
  const synth = () => (window.speechSynthesis && typeof window.SpeechSynthesisUtterance === "function" ? window.speechSynthesis : null);
  function voiceFor(lang) {
    const ss = synth();
    let vs = [];
    try { vs = (ss && ss.getVoices()) || []; } catch (e) { vs = []; }
    const tag = (v) => String(v.lang || "").replace(/_/g, "-").toLowerCase();
    for (const t of TTS_TAGS[lang] || []) {
      const w = t.toLowerCase();
      const hit = vs.filter((v) => (w.includes("-") ? tag(v) === w : tag(v).split("-")[0] === w));
      if (hit.length) return hit.find((v) => /google|natural|premium|enhanced/i.test(v.name || "")) || hit.find((v) => v.default) || hit[0];
    }
    // voices load late in some browsers: only a loaded list without the language counts as missing
    if (vs.length && !state.noVoice.has(lang)) {
      state.noVoice.add(lang);
      toast(`No ${LANG_NAMES[lang] || lang} voice on this device, so the default voice reads it.`, "warn");
    }
    return null;
  }
  let ttsRun = 0, ttsEnd = null;
  // Reads the segments ({text, lang, pitch}) one after another at the chat's speech speed. onSeg runs as each one
  // starts; onEnd(true) after the last, onEnd(false) when other speech starts or it is stopped.
  // Chrome's online voices stop after about 15 seconds of one utterance: read in pieces of a sentence or a few.
  function speechParts(text) {
    const sents = String(text || "").match(/[^.!?…]+(?:[.!?…]+["“”„»)\]]*|$)\s*/g) || [String(text || "")];
    const out = [];
    let cur = "";
    for (let s of sents) {
      s = s.trim();
      while (s.length > 220) {
        const at = s.lastIndexOf(" ", 200);
        const cut = at > 60 ? at : 200;
        if (cur) { out.push(cur); cur = ""; }
        out.push(s.slice(0, cut).trim());
        s = s.slice(cut).trim();
      }
      if (!s) continue;
      if (cur && cur.length + s.length + 1 > 180) { out.push(cur); cur = s; } else cur = cur ? `${cur} ${s}` : s;
    }
    if (cur) out.push(cur);
    return out.length ? out : [String(text || "")];
  }
  function speak(segs, { onSeg, onEnd } = {}) {
    const ss = synth();
    if (!ss) { toast("This browser cannot read aloud.", "warn"); return false; }
    listenSig(segs);
    const my = ++ttsRun, prev = ttsEnd;
    ttsEnd = onEnd || null;
    if (prev) prev(false);
    try { ss.cancel(); } catch (e) { /* nothing was playing */ }
    const rate = Number(sets().tts_rate) || 1;
    const parts = [];
    segs.forEach((s, idx) => speechParts(s.text).forEach((t, k) => parts.push({ s, idx, t, first: k === 0 })));
    let i = 0;
    const next = () => {
      if (my !== ttsRun) return;
      if (i >= parts.length) { const end = ttsEnd; ttsEnd = null; if (end) end(true); return; }
      const p = parts[i++], s = p.s;
      const u = new window.SpeechSynthesisUtterance(p.t);
      u.lang = (TTS_TAGS[s.lang] || TTS_TAGS.en)[0];
      const v = voiceFor(s.lang);
      if (v) { u.voice = v; u.lang = v.lang || u.lang; }
      u.rate = rate;
      u.pitch = s.pitch || 1;
      u.onend = next;
      u.onerror = next;
      if (onSeg && p.first) onSeg(s, p.idx);
      ss.speak(u);
    };
    next();
    return true;
  }
  function stopSpeech() {
    ttsRun++;
    const end = ttsEnd;
    ttsEnd = null;
    try { const ss = synth(); if (ss) ss.cancel(); } catch (e) { /* nothing was playing */ }
    if (end) end(false);
  }
  const lineText = (q) => normLine(q.dataset.q || q.textContent.replace(/^["“„«]|["”“»]$/g, ""));
  function trOf(q) {
    let n = q.nextElementSibling;
    while (n && n.classList.contains("qr-say")) n = n.nextElementSibling;
    return n && n.classList.contains("qtr") ? n : null;
  }
  // Listen first: a line stays blurred until it was played or tapped (every copy of it).
  function markHeard(text) {
    const k = normLine(text);
    if (!k) return;
    state.heard.add(k);
    list.querySelectorAll(".qq").forEach((q) => {
      if (lineText(q) !== k) return;
      q.classList.add("heard");
      const t = trOf(q);
      if (t) t.classList.remove("lf-hide");
    });
  }
  // ---- learning signals: what the reader looks up and listens to (hover, listen, relisten, shadow) ----
  // Batched: one command every SIG_MS (or at SIG_MAX), and at once when the page is hidden or left. Data for the
  // reader's profile only: the notebook checks every one and never gives points for them. Words only, never a line.
  const SIG_MS = 10000, SIG_MAX = 200, SIG_AGAIN = 30000;
  const sig = { q: [], t: 0, seen: new Map(), heard: new Map(), tip: null, hover: 0 };
  const sigWords = (text, n = 20) => [...new Set((String(text ?? "").toLowerCase().match(/[\p{L}\p{N}_]+/gu) || [])
    .filter((w) => w.length <= 40 && !/^\d+$/.test(w)))].slice(0, n);
  function signal(kind, lang, item, value = 1) {
    sig.q.push({ kind, lang, item, value, at: Math.round(Date.now() / 10) / 100, chat: get("chat").id || null });
    if (sig.q.length >= SIG_MAX) sigFlush();
    else if (!sig.t) sig.t = setTimeout(() => sigFlush(), SIG_MS);
  }
  function sigFlush(now = false) {
    clearTimeout(sig.t); sig.t = 0;
    if (!sig.q.length) return;
    while (sig.q.length) send("signals", { batch: sig.q.splice(0, SIG_MAX) });
    if (now) { clearTimeout(flushTimer); flush(); }  // the page is going: no timer may run any more
  }
  // the same look-up again within SIG_AGAIN counts once
  function sigOnce(key) {
    const t = Date.now(), last = sig.seen.get(key);
    if (last && t - last < SIG_AGAIN) return false;
    if (sig.seen.size > 500) sig.seen.clear();
    sig.seen.set(key, t);
    return true;
  }
  // a hard word's meaning (pointer rest, tap, Enter): that word; a German line's meaning (pointer rest, tap): its words,
  // a weaker signal (0.5)
  function hoverSig(n) {
    if (!n || !n.isConnected || !inChat(n)) return;
    if (n.classList.contains("qr-hard")) {
      const w = sigWords(n.textContent, 1)[0];
      if (w && sigOnce("h:" + w)) signal("hover", "en", `w:en:${w}`);
    } else if (n.classList.contains("qq")) {
      const t = lineText(n);
      if (t && sigOnce("l:" + t)) sigWords(t).forEach((w) => signal("hover", "de", `w:de:${w}`, 0.5));
    }
  }
  // a line read aloud, with its words: listen the first time, relisten after (German lines, or one English line)
  function listenSig(segs) {
    let n = 0;
    for (const s of segs) {
      if (!(s.lang === "de" || (s.lang === "en" && segs.length === 1))) continue;
      const k = normLine(s.text);
      if (!k) continue;
      const times = sig.heard.get(k) || 0;
      if (sig.heard.size > 2000) sig.heard.clear();
      sig.heard.set(k, times + 1);
      for (const w of sigWords(k)) { if (n++ >= 60) return; signal(times ? "relisten" : "listen", s.lang, `w:${s.lang}:${w}`); }
    }
  }
  // a shadowing result: the score (0..1) and each word of the line, said (1) or missed (0)
  function shadowSig(lang, r) {
    const words = new Map();
    for (const o of r.ops || []) {
      if (o.op === "extra") continue;
      for (const w of sigWords(o.text, 5)) words.set(w, Math.min(words.has(w) ? words.get(w) : 1, o.op === "same" ? 1 : 0));
    }
    signal("shadow", lang, "", Math.max(0, Math.min(1, (Number(r.score) || 0) / 100)));
    [...words].slice(0, 40).forEach(([w, v]) => signal("shadow", lang, `w:${lang}:${w}`, v));
  }
  function sayLine(q) {
    const text = lineText(q);
    markHeard(text);
    speak([{ text, lang: "de" }], { onSeg: () => q.classList.add("speaking"), onEnd: () => q.classList.remove("speaking") });
  }
  function setDramaBtn(root, on) {
    const b = list.querySelector(`.qr-msg[data-root="${root}"] .qr-drama`);
    if (!b) return;
    b.classList.toggle("on", on);
    b.setAttribute("aria-pressed", String(on));
    const label = on ? "Stop the audio drama" : "Audio drama: read this reply aloud";
    b.setAttribute("aria-label", label);
    b.title = label;
  }
  // The whole reply in order: narration with an English voice, German speech with a German voice, a pitch per speaker.
  function playDrama(it) {
    if (state.playing === it.root) { stopSpeech(); return; }
    const segs = dramaSegs(it.content, state.pitches);
    if (!segs.length) return;
    const root = it.root;
    const paras = () => [...list.querySelectorAll(`.qr-msg[data-root="${root}"] .qr-para`)];
    const ok = speak(segs, {
      onSeg: (s) => { paras().forEach((p, i) => p.classList.toggle("reading", i === s.pi)); if (s.lang === "de") markHeard(s.text); },
      onEnd: () => { if (state.playing === root) state.playing = null; paras().forEach((p) => p.classList.remove("reading")); setDramaBtn(root, false); },
    });
    if (ok) { state.playing = root; setDramaBtn(root, true); }
  }

  // ---------- learning: what a rendered reply gets ----------
  // German lines (.qq): a speaker button, gender colors for the nouns the server found, a cloze gap, the listen-first
  // veil. Story paragraphs and their Indonesian version: a speaker button. Hard English words: their Indonesian meaning.
  // Everything works on the sanitized DOM, after md(), so the markup of md() and the .qq spans stay as they are.
  function decorate(node, it) {
    if (it.kind !== "bot") return;
    const s = sets(), story = storyChat() && !it.ooc;
    const nouns = it.nouns && typeof it.nouns === "object" && !Array.isArray(it.nouns) ? it.nouns : null;
    const nre = nouns ? termRe(Object.keys(nouns)) : null;
    node.querySelectorAll(".qr-md .qq").forEach((q) => {
      const text = lineText(q);
      if (story && s.cloze) clozeLine(q, text, nouns);
      if (nre) wrapText(q, nre, (w) => {
        const g = String(nouns[w] || "").toLowerCase(), sp = document.createElement("span");
        sp.className = `g-${["m", "f", "n"].includes(g) ? g : "x"}`;
        sp.dataset.g = g;
        sp.textContent = w;
        return sp;
      }, ".cz-ans");
      const heard = state.heard.has(text), t = trOf(q);
      q.classList.toggle("heard", heard);
      if (t && !heard) t.classList.add("lf-hide");
      const b = document.createElement("button");
      b.type = "button"; b.className = "qr-say"; b.dataset.act = "say-line"; b.title = "Listen";
      b.setAttribute("aria-label", "Listen to this line");
      b.innerHTML = icon("volume");
      q.after(b);
    });
    if (story) node.querySelectorAll(".qr-para").forEach((p, i) => {
      const blocks = [...p.querySelectorAll("p, li, blockquote, h3, h4, h5, h6")].filter((x) => !x.closest(".qr-trid"));
      (blocks[blocks.length - 1] || p).insertAdjacentHTML("beforeend", `<button type="button" class="qr-say qr-say-p" data-act="say-para" data-pi="${i}" title="Read this paragraph aloud" aria-label="Read this paragraph aloud">${icon("play")}</button>`);
      const tr = p.querySelector(".qr-trid");
      if (tr) tr.insertAdjacentHTML("beforeend", `<button type="button" class="qr-say qr-say-id" data-act="say-id" title="Read aloud" aria-label="Read the Indonesian aloud">${icon("volume")}</button>`);
    });
    if (Array.isArray(it.hard) && it.hard.length) {
      const mean = new Map(it.hard.filter((h) => h && h.word).map((h) => [String(h.word).toLowerCase(), String(h.id || "")]));
      const re = termRe([...mean.keys()], "i");
      node.querySelectorAll(".qr-md").forEach((m) => wrapText(m, re, (w) => {
        const sp = document.createElement("span"), meaning = mean.get(w.toLowerCase()) || "";
        sp.className = "qr-hard"; sp.tabIndex = 0; sp.dataset.mean = meaning; sp.textContent = w;
        sp.setAttribute("role", "button");
        sp.setAttribute("aria-label", `${w}, in Indonesian: ${meaning}`);
        return sp;
      }, ".qq, .qtr, code, pre, a, .qr-trid, button, .qr-hard, .qr-ooc"));
    }
  }
  // Cloze: one content word of the line (a noun when the server named some) becomes a small field.
  function clozeLine(q, text, nouns) {
    const toks = [], walker = document.createTreeWalker(q, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) { const n = walker.currentNode; for (const m of n.nodeValue.matchAll(WORD_RE)) toks.push({ n, i: m.index, w: m[0] }); }
    if (toks.length < 2) return;
    const cand = toks.filter((t) => t.w.length >= 4 && !STOP_DE.has(t.w.toLowerCase()) && !/^\p{N}+$/u.test(t.w));
    if (!cand.length) return;
    const nn = nouns ? cand.filter((t) => Object.prototype.hasOwnProperty.call(nouns, t.w)) : [];
    const pool = nn.length ? nn : cand, pick = pool[hashStr(text) % pool.length];
    const st = state.cloze.get(text) || {};
    const word = pick.n.splitText(pick.i);
    word.splitText(pick.w.length);
    word.replaceWith(st.done ? clozeAns(pick.w, st.v, st.ok) : clozeInput(pick.w, text, st.v));
  }
  function clozeInput(answer, key, value) {
    const inp = document.createElement("input");
    inp.className = "cz"; inp.type = "text"; inp.dataset.a = answer; inp.dataset.k = key; inp.value = value || "";
    inp.autocomplete = "off"; inp.spellcheck = false;
    inp.setAttribute("autocapitalize", "off"); inp.setAttribute("enterkeyhint", "done");
    inp.setAttribute("aria-label", "Missing word: type it, then press Enter");
    inp.style.width = `${Math.max(4, answer.length) + 1}ch`;
    return inp;
  }
  function clozeAns(answer, typed, ok) {
    const sp = document.createElement("span");
    sp.className = `cz-ans ${ok ? "ok" : "bad"}`;
    if (!ok && typed) { const x = document.createElement("s"); x.textContent = typed; sp.appendChild(x); }
    sp.appendChild(document.createTextNode(answer));
    return sp;
  }
  function checkCloze(inp) {
    const a = inp.dataset.a, v = inp.value.trim(), k = inp.dataset.k, q = inp.closest(".qq");
    const ok = !!v && wordKey(v.replace(/[.,!?;:"“”„«»]+$/g, "")) === wordKey(a);
    state.cloze.set(k, { v, done: true, ok });
    inp.replaceWith(clozeAns(a, v, ok));
    if (ok) send("skill_add", { lang: "de", skill: "read", points: 1 });
    if (q) { q.focus({ preventScroll: true }); if (state.lc && state.lc.q === q) renderCard(); }
  }
  // Tooltips (English of a line, meaning of a hard word) shift so they stay inside the column on a phone.
  function tipFix(n) {
    const col = $(".qr-col"), cr = col.getBoundingClientRect(), r = n.getClientRects()[0] || n.getBoundingClientRect();
    const w = Math.max(120, Math.min(420, cr.width - 16));
    const est = Math.min(w, (n.dataset.tr || n.dataset.mean || "").length * (n.classList.contains("qq") ? 8.6 : 7.6) + 26);
    let x = 0;
    if (r.left + est > cr.right - 8) x = cr.right - 8 - est - r.left;
    if (r.left + x < cr.left + 8) x = cr.left + 8 - r.left;
    n.style.setProperty("--tipx", `${Math.round(x)}px`);
    n.style.setProperty("--tipw", `${Math.round(w)}px`);
  }

  // ---------- learning: line card ----------
  // Pointing at a German line (or tapping it) opens a small card with its meanings, word order and practice buttons.
  // It sits above the line when there is room, so the next paragraph stays readable.
  const lcBox = document.createElement("div");
  lcBox.className = "qr-lc";
  lcBox.hidden = true;
  lcBox.setAttribute("role", "dialog");
  lcBox.setAttribute("aria-label", "German line");
  $(".qr-col").appendChild(lcBox);
  let lcTimer = 0;
  const inChat = (q) => list.contains(q) || liveBox.contains(q);
  const clozeGap = (q) => { const i = q && q.querySelector("input.cz"); return i ? i.dataset.a : ""; };
  const lfBlocked = (q) => !!sets().listen_first && !q.classList.contains("heard");
  const GENDER_ART = { m: "der", f: "die", n: "das" };
  // A breakdown asked for less than 30 s ago is still on its way; an older one (no answer came) can be asked again.
  const WO_WAIT = 30000;
  const woPending = (k) => state.woAsk.has(k) && Date.now() - state.woAsk.get(k) < WO_WAIT;
  let woTimer = 0;
  function askWo(text, explicit) {
    const k = normLine(text);
    if (!k || state.wo.has(k) || woPending(k)) return;
    if (!explicit && (sets().learn_wo === false || state.woErr.has(k))) return;  // without the background breakdowns (or after a failure) only a click asks
    state.woAsk.set(k, Date.now());
    state.woErr.delete(k);
    send("wordorder", { text: k });
  }
  function openCard(q, pinned, focus) {
    clearTimeout(lcTimer);
    if (state.lc && state.lc.q !== q) { state.lc.q.classList.remove("lc-on"); state.lc.q.removeAttribute("aria-expanded"); }
    const root = Number(((q.closest(".qr-msg") || {}).dataset || {}).root) || null;
    const tr = q.dataset.tr || "", trId = q.dataset.trl === "id";  // the translation in brackets: English or Indonesian
    state.lc = { q, text: lineText(q), en: trId ? "" : tr, id: trId ? tr : "", root, pinned: !!pinned };
    q.classList.add("lc-on");
    q.setAttribute("aria-expanded", "true");
    askWo(state.lc.text, false);
    lcBox.hidden = false;
    renderCard();
    if (focus) focusCard();
  }
  function focusCard() { const b = lcBox.querySelector('.qr-lc-btns button'); if (b) b.focus({ preventScroll: true }); }
  function closeCard(refocus) {
    clearTimeout(lcTimer); clearTimeout(woTimer);
    const c = state.lc;
    state.lc = null;
    lcBox.hidden = true;
    lcBox.innerHTML = "";
    if (!c) return;
    c.q.classList.remove("lc-on");
    c.q.removeAttribute("aria-expanded");
    if (refocus && c.q.isConnected) c.q.focus({ preventScroll: true });
  }
  function renderCard() {
    const c = state.lc;
    if (!c) return;
    const wo = state.wo.get(c.text), gap = clozeGap(c.q);
    const shown = gap ? c.text.replace(termRe([gap]), "____") : c.text;
    // the story's own translation first; the other language from the word-order breakdown
    const idText = c.id || (wo ? (wo.id || []).map((x) => x.text).join(" ") : "");
    const enText = c.en || (wo ? (wo.en || []).map((x) => x.text).join(" ") : "");
    const nouns = gap ? [] : [...new Map([...c.q.querySelectorAll("[data-g]")].map((n) => [n.textContent, n.dataset.g])).entries()];
    const asking = !wo && !gap && woPending(c.text), err = state.woErr.get(c.text);
    clearTimeout(woTimer);
    if (asking) woTimer = setTimeout(() => { if (state.lc && state.lc.text === c.text) renderCard(); }, WO_WAIT - (Date.now() - state.woAsk.get(c.text)) + 50);
    const woPart = gap ? '<div class="qr-muted">Fill the gap first; the word order shows after that.</div>'
      : wo ? `<div class="wo-row qr-lc-chunks">${(wo.chunks || []).map((ch) => `<span class="wo-chip wo-${esc(ch.role || "other")}${ch.gender ? ` g-${esc(ch.gender)}` : ""}"><span>${esc(ch.text)}</span><small>${esc(ch.gloss || "")}${ch.article ? ` · ${esc(ch.article)}` : ""}</small></span>`).join("")}</div>
        <button type="button" class="qr-linkbtn" data-act="lc-wo-full">Full breakdown with English and Indonesian order</button>`
      : asking ? '<div class="qr-muted">Breaking the line down…</div>'
      : `${err ? `<div class="qr-muted">${esc(err)}</div>` : ""}<button type="button" class="qr-btn qr-sm" data-act="lc-wo" aria-label="${err ? "Try the word order again" : "Show the word order"}">${icon("learn")}${err ? "Try again" : "Word order"}</button>`;
    lcBox.innerHTML = `<div class="qr-lc-head"><span class="qr-lc-de" lang="de">${esc(shown)}</span>
        <button type="button" class="qr-icon qr-xs" data-act="lc-close" title="Close" aria-label="Close">${icon("x")}</button></div>
      ${idText ? `<div class="qr-lc-mean"><span class="qr-lc-tag">ID</span><span lang="id">${esc(idText)}</span></div>`
        : asking ? '<div class="qr-lc-mean"><span class="qr-lc-tag">ID</span><span class="qr-muted">…</span></div>' : ""}
      ${enText ? `<div class="qr-lc-mean"><span class="qr-lc-tag">EN</span><span lang="en">${esc(enText)}</span></div>`
        : asking ? '<div class="qr-lc-mean"><span class="qr-lc-tag">EN</span><span class="qr-muted">…</span></div>' : ""}
      ${nouns.length ? `<div class="qr-lc-nouns">${nouns.map(([w, g]) => `<span class="g-${esc(g)}">${GENDER_ART[g] || ""} ${esc(w)}</span>`).join(" · ")}</div>` : ""}
      <div class="qr-lc-wo">${woPart}</div>
      <div class="qr-lc-btns">
        <button type="button" class="qr-btn qr-sm" data-act="lc-say" aria-label="Listen to the line">${icon("volume")}Listen</button>
        <button type="button" class="qr-btn qr-sm" data-act="lc-switch" aria-label="Switch the subject">${icon("swap")}Subject</button>
        <button type="button" class="qr-btn qr-sm" data-act="lc-save" aria-label="Save the sentence to the deck">${icon("bookmark")}Save</button>
        <button type="button" class="qr-btn qr-sm" data-act="lc-shadow" aria-label="Shadow: say the line after it">${icon("repeat")}Shadow</button>
        <button type="button" class="qr-btn qr-sm" data-act="lc-explain" aria-label="Explain the grammar">${icon("learn")}Explain</button></div>
      ${gameOn() ? `<div class="qr-lc-game"><span class="qr-muted">The story's German is</span>
        <button type="button" class="qr-chip" data-act="g-adjust" data-dir="easier" aria-label="Too hard: simpler German from the next reply">Too hard</button>
        <button type="button" class="qr-chip" data-act="g-adjust" data-dir="harder" aria-label="Too easy: a bit more German from the next reply">Too easy</button></div>` : ""}`;
    placeCard();
  }
  function placeCard() {
    const c = state.lc;
    if (!c || lcBox.hidden) return;
    if (!c.q.isConnected) { closeCard(); return; }
    const col = $(".qr-col"), cr = col.getBoundingClientRect(), sr = scroll.getBoundingClientRect();
    const rects = c.q.getClientRects(), first = rects[0] || c.q.getBoundingClientRect(), last = rects[rects.length - 1] || first;
    const w = Math.max(220, Math.min(440, col.clientWidth - 16));
    lcBox.style.width = `${w}px`;
    const h = lcBox.offsetHeight;
    const above = first.top - sr.top >= h + 10;
    lcBox.style.left = `${Math.round(Math.max(8, Math.min(first.left - cr.left, col.clientWidth - w - 8)))}px`;
    lcBox.style.top = `${Math.round(above ? first.top - cr.top - h - 6 : last.bottom - cr.top + 6)}px`;
    lcBox.classList.toggle("below", !above);
  }
  // after a redraw the card follows its line into the new markup, or closes when the line is gone
  function reanchorCard() {
    const c = state.lc;
    if (!c) return;
    if (c.q.isConnected) { placeCard(); return; }
    const all = [...list.querySelectorAll(".qq")].filter((q) => lineText(q) === c.text);
    const q = all.find((x) => Number((x.closest(".qr-msg") || {}).dataset?.root) === c.root) || all[0];
    if (!q) { closeCard(); return; }
    c.q = q;
    q.classList.add("lc-on");
    q.setAttribute("aria-expanded", "true");
    renderCard();
  }
  // A click or tap on a German line: listen first reveals it, else the card opens (pinned) or closes.
  function lineClick(q, fromKey) {
    if (lfBlocked(q)) { markHeard(lineText(q)); return; }
    if (cardOn()) {
      if (state.lc && state.lc.q === q) {
        if (state.lc.pinned && !fromKey) closeCard();
        else { state.lc.pinned = true; if (fromKey) focusCard(); }
      } else { openCard(q, true, fromKey); hoverSig(q); }
      return;
    }
    if (state.learn) send("learn", { text: q.textContent.replace(/^["“„«]|["”“»]$/g, "") });
  }

  // ---------- learning: corrections ----------
  const diffHTML = (diff) => (Array.isArray(diff) ? diff : []).map((d) => (d.op === "del" ? `<del class="df-del">${esc(d.text)}</del>`
    : d.op === "add" ? `<ins class="df-add">${esc(d.text)}</ins>` : `<span>${esc(d.text)}</span>`)).join(" ");
  const sayBtn = (text, lang, label = "Listen") => (text ? `<button type="button" class="qr-say" data-act="say-text" data-lang="${lang}" data-text="${esc(text)}" title="${label}" aria-label="${label}">${icon("volume")}</button>` : "");
  // corrected, natural with its meanings, why, and Save mistake (src: "msg" for a message, "ch" for the challenge)
  function corrBody(c, src, id) {
    const lang = c.lang === "en" ? "en" : "de";
    const row = (k, v, extra = "", vlang = "") => (v ? `<div class="qr-corr-row"><span class="qr-corr-k">${k}</span><span${vlang ? ` lang="${vlang}"` : ""}>${esc(v)}${extra}</span></div>` : "");
    const nat = c.natural && normLine(c.natural) !== normLine(c.corrected || c.original) ? c.natural : "";
    return `${c.ok ? "" : row("Corrected", c.corrected, sayBtn(speechOf(c.corrected), lang), lang)}
      ${row(c.ok ? "More natural" : "Natural", nat, sayBtn(speechOf(nat), lang), lang)}
      ${lang === "de" ? row("English", c.natural_tr) : ""}${row("Indonesian", c.natural_id, "", "id")}
      ${Array.isArray(c.why) && c.why.length ? `<ul class="qr-corr-why">${c.why.map((w) => `<li>${esc(w)}</li>`).join("")}</ul>` : ""}
      ${c.ok ? "" : `<button type="button" class="qr-btn qr-sm" data-act="save-mistake" data-src="${src}" ${id ? `data-id="${id}"` : ""} aria-label="Save this mistake to the deck">${icon("bookmark")}Save mistake</button>`}`;
  }
  function corrHTML(it) {
    const c = it.correction;
    if ((!c || typeof c !== "object") && it.correction_error) return `<div class="qr-corr qr-corr-err" title="${esc(it.correction_error)}">${icon("warn")}<span>Correction failed</span><span aria-hidden="true">·</span>
      <button type="button" class="qr-linkbtn" data-act="correct" data-id="${Number(it.id)}" aria-label="Correction failed: try again">Try again</button></div>`;
    if (!c || typeof c !== "object") return "";
    const k = `corr-${it.id}`;
    const sum = c.ok ? `${icon("check")}<span>Looks right</span>`
      : `${icon("edit")}<span class="qr-corr-diff">${diffHTML(c.diff) || esc(c.corrected)}</span>`;
    return `<details class="qr-corr ${c.ok ? "ok" : "fix"}" data-key="${k}" ${state.open.has(k) ? "open" : ""}>
      <summary title="${c.ok ? "Your message looks right" : "Correction: open for details"}">${sum}</summary><div class="qr-corr-body">${corrBody(c, "msg", it.id)}</div></details>`;
  }

  // ---------- learning: writing help ----------
  function askHw(t) {
    if (state.hw) clearTimeout(state.hw.timer);
    const hw = { loading: true, input: t };
    hw.req = ask("help_write", "help_write", { text: t });
    hw.timer = setTimeout(() => { if (state.hw === hw && hw.loading) { state.hw = { error: "No answer came back. Try again.", input: t }; renderHw(); } }, 90000);
    state.hw = hw;
    renderHw();
  }
  function renderHw() {
    const box = $(".qr-hw"), h = state.hw;
    box.hidden = !h;
    if (!h) { box.innerHTML = ""; return; }
    const head = (lang) => `<div class="qr-hw-head"><b>${icon("pen")}Help me write</b>${lang ? `<span class="qr-muted">${LANG_NAMES[lang]}</span>` : ""}
      <button type="button" class="qr-icon qr-xs" data-act="hw-close" title="Close" aria-label="Close the writing help">${icon("x")}</button></div>`;
    const inp = String(h.input || ""), draft = esc(inp.length > 80 ? `${inp.slice(0, 80)}…` : inp);
    if (h.loading) {
      box.innerHTML = `${head("")}<div class="qr-muted">Writing options for “${draft}”…</div>`;
      return;
    }
    if (h.error) {
      box.innerHTML = `${head("")}<div class="qr-muted">${esc(h.error)}</div>
        <div class="qr-row"><button type="button" class="qr-btn qr-sm" data-act="hw-retry" aria-label="Try the writing help again">${icon("refresh")}Try again</button></div>`;
      return;
    }
    const lang = h.lang === "en" ? "en" : "de";
    box.innerHTML = `${head(lang)}${h.action ? `<div class="qr-hw-action"><span class="qr-lc-tag">ACTION</span><span>${esc(h.action)}</span></div>` : ""}
      ${(h.options || []).map((o, i) => `<div class="qr-hw-opt"><div class="qr-hw-top"><span class="qr-badge">${esc(o.level || "")}</span><b>${esc(o.label || "")}</b></div>
        <div class="qr-hw-line" lang="${lang}">${esc(o.text)}</div>
        ${o.en ? `<div class="qr-hw-mean"><span class="qr-lc-tag">EN</span><span>${esc(o.en)}</span></div>` : ""}
        ${o.id ? `<div class="qr-hw-mean"><span class="qr-lc-tag">ID</span><span lang="id">${esc(o.id)}</span></div>` : ""}
        <div class="qr-row"><button type="button" class="qr-btn qr-sm" data-act="say-text" data-lang="${lang}" data-text="${esc(speechOf(o.text))}" aria-label="Listen to this option">${icon("volume")}Listen</button>
          <button type="button" class="qr-btn qr-sm qr-primary" data-act="hw-insert" data-i="${i}" aria-label="Insert this option into the message box">${icon("check")}Insert</button></div></div>`).join("")
        || '<div class="qr-muted">No options came back. Try again.</div>'}`;
  }

  // ---------- learning: speaking (recording, dictation, shadowing) ----------
  function stopRec(cancel) { const r = state.rec; if (r) { state.rec = null; r.stop(!!cancel); } }
  // One recording at a time. o: {lang, purpose, ref, maxMs, onState(idle|starting|rec|wait), onText(text), onPartial?,
  // onError?(message), box? (the shadow box it belongs to)}
  function record(o) {
    stopRec(true);
    return sets().stt_engine === "whisper" ? recWhisper(o) : recBrowser(o);
  }
  function recBrowser(o) {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) { toast("This browser has no speech recognition. Choose Whisper under Listening and speaking in the Learn tab.", "warn", true); o.onState("idle"); return false; }
    let r;
    try { r = new SR(); } catch (e) { toast(`Speech recognition did not start: ${e.message || e}`, "warn"); o.onState("idle"); return false; }
    r.lang = o.lang === "en" ? "en-US" : "de-DE";
    r.interimResults = !!o.onPartial;
    r.continuous = o.purpose === "dictate";
    r.maxAlternatives = 1;
    let fin = "", cancelled = false, ended = false;
    const timer = setTimeout(() => { try { r.stop(); } catch (e) { /* already stopped */ } }, o.maxMs || 15000);
    r.onresult = (e) => {
      let f = "", tmp = "";
      for (let i = 0; i < e.results.length; i++) { const x = e.results[i]; if (x.isFinal) f += `${x[0].transcript} `; else tmp += x[0].transcript; }
      fin = f.trim();
      if (o.onPartial) o.onPartial(`${f}${tmp}`.trim());
    };
    r.onerror = (e) => {
      const msg = { "not-allowed": "Microphone access was blocked.", "service-not-allowed": "Speech recognition is blocked in this browser.",
        "no-speech": "I heard nothing. Try again.", "audio-capture": "No microphone found.",
        network: "Browser speech recognition needs an internet connection." }[e.error];
      if (msg && !cancelled) toast(msg, "warn");
    };
    r.onend = () => {
      if (ended) return;
      ended = true;
      clearTimeout(timer);
      if (state.rec && state.rec.r === r) state.rec = null;
      o.onState("idle");
      if (!cancelled) o.onText(fin);
    };
    state.rec = { purpose: o.purpose, box: o.box, r, stop: (cancel) => { cancelled = cancel; try { r.stop(); } catch (e) { /* already stopped */ } } };
    try { r.start(); } catch (e) {
      clearTimeout(timer); state.rec = null;
      toast(`Speech recognition did not start: ${e.message || e}`, "warn"); o.onState("idle"); return false;
    }
    o.onState("rec");
    return true;
  }
  // Whisper: record with MediaRecorder, send the audio with stt; the text comes back as aux "stt".
  async function recWhisper(o) {
    const st = (get("server").stt || {}).state;
    if (st && st !== "ready") {
      toast(st === "installing" ? "Whisper is still installing. Try again in a moment." : "Whisper is not ready. Install it under Listening and speaking in the Learn tab.", "warn", true);
      o.onState("idle");
      return false;
    }
    const md = navigator.mediaDevices;
    if (!md || !md.getUserMedia || typeof window.MediaRecorder !== "function") { toast("This browser cannot record audio.", "warn"); o.onState("idle"); return false; }
    const token = { stopped: false, cancel: false };
    let mr = null, stream = null, timer = 0;
    const me = { purpose: o.purpose, box: o.box, token, stop: (cancel) => { token.stopped = true; token.cancel = cancel; if (mr && mr.state !== "inactive") mr.stop(); } };
    state.rec = me;
    o.onState("starting");
    try { stream = await md.getUserMedia({ audio: true }); } catch (e) {
      if (state.rec === me) state.rec = null;
      toast("Microphone access was blocked.", "warn"); o.onState("idle"); return false;
    }
    const release = () => stream.getTracks().forEach((t) => t.stop());
    if (token.stopped) { release(); o.onState("idle"); return false; }
    const types = ["audio/webm;codecs=opus", "audio/webm", "audio/ogg;codecs=opus", "audio/mp4"];
    const mime = types.find((t) => window.MediaRecorder.isTypeSupported && window.MediaRecorder.isTypeSupported(t)) || "";
    try { mr = new window.MediaRecorder(stream, mime ? { mimeType: mime } : undefined); } catch (e) {
      release(); if (state.rec === me) state.rec = null;
      toast("This browser cannot record audio.", "warn"); o.onState("idle"); return false;
    }
    const parts = [];
    mr.ondataavailable = (e) => { if (e.data && e.data.size) parts.push(e.data); };
    mr.onstop = async () => {
      clearTimeout(timer);
      release();
      if (state.rec === me) state.rec = null;
      if (token.cancel || !parts.length) { o.onState("idle"); return; }
      const type = mr.mimeType || mime || parts[0].type || "audio/webm";
      o.onState("wait");
      let b64 = "";
      try { b64 = await readB64(new Blob(parts, { type })); } catch (e) { toast("Could not read the recording.", "warn"); o.onState("idle"); return; }
      const key = `${o.purpose}|${o.ref || ""}`;
      const w = { ...o, timer: setTimeout(() => {
        if (state.sttWait.get(key) !== w) return;
        state.sttWait.delete(key); o.onState("idle");
        if (o.onError) o.onError("No text came back from Whisper. Try again.");
      }, 120000) };
      state.sttWait.set(key, w);
      send("stt", { b64, mime: type, lang: o.lang, purpose: o.purpose, ref: o.ref || "" });
    };
    mr.start();
    o.onState("rec");
    timer = setTimeout(() => { if (mr.state !== "inactive") mr.stop(); }, o.maxMs || 15000);
    return true;
  }
  // Whisper's answer, text or {error}: only for a recording still waiting (not sent, cancelled or timed out meanwhile).
  function sttDone(d) {
    const key = `${d.purpose}|${d.ref || ""}`, w = state.sttWait.get(key);
    if (!w) return;
    state.sttWait.delete(key); clearTimeout(w.timer); w.onState("idle");
    if (d.error) { if (w.onError) w.onError(String(d.error)); else failToast(String(d.error)); return; }
    w.onText(String(d.text || "").trim());
  }
  // a dictation still waiting for Whisper ends without its text (the message went, or the chat changed)
  function dropDictation() {
    state.dictGen++;
    const w = state.sttWait.get("dictate|");
    if (w) { clearTimeout(w.timer); state.sttWait.delete("dictate|"); w.onState("idle"); }
  }
  function setMic(st) {
    const m = $(".qr-mic");
    m.classList.toggle("rec", st === "rec");
    m.classList.toggle("wait", st === "wait" || st === "starting");
    m.setAttribute("aria-pressed", String(st === "rec"));
    const label = st === "rec" ? "Stop dictation" : st === "wait" ? "Turning your recording into text…" : `Dictate in ${LANG_NAMES[dictLang()]}`;
    m.setAttribute("aria-label", label);
    m.title = label;
  }
  const syncMic = () => { if (!(state.rec && state.rec.purpose === "dictate")) setMic("idle"); };
  // Dictation goes in at the caret and afterwards only rewrites the words it put there itself: what is typed meanwhile
  // stays. Text that arrives after the message was sent is dropped.
  function dictate() {
    if (state.rec && state.rec.purpose === "dictate") { stopRec(false); return; }
    const gen = state.dictGen, d = { at: 0, text: "" };
    const caret = () => { const s = input.selectionEnd; return typeof s === "number" && s <= input.value.length ? s : input.value.length; };
    const place = (t) => {
      if (state.dictGen !== gen) return;
      t = String(t || "").trim();
      const v = input.value, old = d.text;
      let at = old ? d.at : caret();
      if (old && v.slice(at, at + old.length) !== old) {  // typing before it moved it: the nearest copy
        const a = v.lastIndexOf(old, at), b = v.indexOf(old, at);
        at = a < 0 ? b : b < 0 ? a : at - a <= b - at ? a : b;
      }
      let len = old.length;
      if (at < 0) { at = caret(); len = 0; }  // its words were changed by hand: they stay, new words go to the caret
      const before = v.slice(0, at), after = v.slice(at + len);
      const ins = t ? `${before && !/\s$/.test(before) ? " " : ""}${t}${/^[\p{L}\p{N}]/u.test(after) ? " " : ""}` : "";
      const focused = rootActive() === input, s0 = input.selectionStart, s1 = input.selectionEnd;
      input.value = before + ins + after;
      d.at = at; d.text = ins;
      if (focused) {
        const fix = (p) => (p < at ? p : p > at + len ? p + ins.length - len : at + ins.length);
        input.setSelectionRange(fix(s0), fix(s1));
      }
      grow();
    };
    record({ lang: dictLang(), purpose: "dictate", ref: "", maxMs: 60000, onState: setMic, onPartial: place,
      onText: (t) => { if (t && state.dictGen === gen) { place(t); input.focus(); } },
      onError: (m) => failToast(`Dictation failed: ${m}`) });
  }
  function shadowHTML(text, lang, en) {
    return `<div class="qr-shadow" data-text="${esc(text)}" data-lang="${lang}">
      <div class="qr-sh-line" lang="${lang}">${esc(text)}</div>${en ? `<div class="qr-muted">${esc(en)}</div>` : ""}
      <div class="qr-row qr-wrap"><button type="button" class="qr-btn qr-sm" data-act="sh-play" aria-label="Play the line">${icon("volume")}Play</button>
        <button type="button" class="qr-btn qr-sm qr-primary qr-sh-go" data-act="sh-go" aria-label="Play the line, then record yourself saying it">${icon("mic")}Shadow it</button></div>
      <div class="qr-sh-status qr-muted" aria-live="polite">The line plays, then the microphone records you saying it.</div>
      <div class="qr-sh-out"></div></div>`;
  }
  // Shadow: play the line, record the reader, compare word by word, score, speaking points.
  function shadowGo(box) {
    if (state.rec && state.rec.box === box) { stopRec(false); return; }
    const lang = box.dataset.lang === "en" ? "en" : "de", ref = speechOf(box.dataset.text);
    const btn = box.querySelector(".qr-sh-go"), status = box.querySelector(".qr-sh-status");
    const show = (s, msg) => {
      box.classList.toggle("rec", s === "rec");
      btn.innerHTML = s === "rec" ? `${icon("stop")}Stop` : `${icon("mic")}Shadow it`;
      btn.setAttribute("aria-label", s === "rec" ? "Stop recording" : "Play the line, then record yourself saying it");
      btn.disabled = ["play", "starting", "wait"].includes(s);
      status.textContent = msg;
    };
    const go = () => {
      if (!box.isConnected) return;
      record({ lang, purpose: "shadow", ref, box, maxMs: Math.min(25000, 4000 + words(ref) * 700),
        onState: (s) => show(s, { rec: "Recording: say the line now, then tap Stop.", wait: "Turning your recording into text…", starting: "Starting the microphone…" }[s] || ""),
        onText: (said) => shadowResult(box, ref, lang, said),
        onError: (m) => { if (box.isConnected) status.textContent = `Could not turn the recording into text: ${m}`; } });
      if (state.rec) state.rec.box = box;
    };
    show("play", "Listen…");
    if (lang === "de") markHeard(ref);
    if (!speak([{ text: ref, lang }], { onEnd: (done) => { if (done) go(); else show("idle", ""); } })) go();
  }
  function shadowResult(box, ref, lang, said) {
    if (!box.isConnected) return;
    const out = box.querySelector(".qr-sh-out"), status = box.querySelector(".qr-sh-status");
    if (!said) { status.textContent = "I heard nothing. Try again."; return; }
    const r = compareWords(ref, said);
    shadowSig(lang, r);
    status.textContent = "";
    out.innerHTML = `<div class="qr-score ${r.score >= 80 ? "ok" : r.score >= 50 ? "mid" : "low"}"><b>${r.score}</b><span>/100</span></div>
      <div class="qr-sh-words" lang="${lang}">${r.ops.map((o) => `<span class="sh-${o.op}">${esc(o.text)}</span>`).join(" ")}</div>
      <div class="qr-muted">You said: “${esc(said)}”</div>
      <div class="qr-muted"><span class="sh-miss">missed</span> · <span class="sh-extra">extra</span></div>`;
    box.dataset.score = String(r.score);
    const pts = r.score >= 90 ? 3 : r.score >= 70 ? 2 : r.score >= 40 ? 1 : 0;
    if (pts) send("skill_add", { lang, skill: "speak", points: pts, score: r.score });  // a good score: talk XP in game mode
    if (state.sess && modal.contains(box)) state.sess.score = r.score;
  }

  // ---------- learning: switch the subject ----------
  // Every subject's version of the line; words keep the word-order colors of the original, changed words are bold.
  function switchHTML(d) {
    const orig = d.text || "", wo = state.wo.get(normLine(orig));
    const otoks = orig.match(WORD_RE) || [], roles = [];
    if (wo) for (const ch of wo.chunks || []) for (const w of String(ch.text || "").match(WORD_RE) || []) roles.push([wordKey(w), ch.role || "other"]);
    const byIdx = roles.length && roles.length === otoks.length ? roles.map((r) => r[1]) : null, byWord = new Map(roles);
    const rows = (d.rows || []).map((r) => {
      const changed = new Set((r.changed || []).map(wordKey));
      const parts = String(r.sentence || "").split(/([\p{L}\p{N}]+(?:['’-][\p{L}\p{N}]+)*)/u);
      const n = (parts.length - 1) / 2;
      let wi = 0;
      const html = parts.map((p, i) => {
        if (!(i % 2)) return esc(p);
        const k = wordKey(p), role = (byIdx && n === byIdx.length ? byIdx[wi] : byWord.get(k)) || "", ch = changed.has(k);
        wi++;
        const cls = `${role ? `wo-t wo-${esc(role)}` : ""}${ch ? " sw-ch" : ""}`.trim();
        return cls ? `<${ch ? "b" : "span"} class="${cls}">${esc(p)}</${ch ? "b" : "span"}>` : esc(p);
      }).join("");
      return `<div class="qr-sw-row"><span class="wo-chip wo-subject wo-key">${esc(r.subject)}</span>
        <div class="qr-sw-body"><div class="qr-sw-de" lang="de">${html}${sayBtn(r.sentence, "de")}</div>
        ${r.en ? `<div class="qr-muted">${esc(r.en)}</div>` : ""}${r.id ? `<div class="qr-muted" lang="id">${esc(r.id)}</div>` : ""}</div></div>`;
    }).join("");
    return `<div class="qr-help">The same sentence for each subject. Changed words are bold${wo ? "; colors follow the word order" : ""}.</div>
      <div class="qr-sw-orig" lang="de">${esc(orig)}</div>${rows || '<div class="qr-muted">No forms came back. Try again.</div>'}
      ${wo ? `<div class="wo-row wo-legend">${WO_ROLES.map((r) => `<span class="wo-chip wo-${r} wo-key">${r}</span>`).join("")}</div>` : ""}`;
  }

  // ---------- learning: Learn tab pieces ----------
  const kindOf = (x) => (["word", "sentence", "mistake"].includes(x.kind) ? x.kind : "word");
  function flashHTML(card, act = "review") {
    const k = kindOf(card), lang = ["de", "en", "id"].includes(card.lang) ? card.lang : "de";
    const sayTxt = k === "mistake" ? card.translation : card.term;
    return `<div class="qr-flash ${k}"><div class="qr-flash-kind">${k === "mistake" ? "Fix this" : k === "sentence" ? "Sentence" : "Word"}</div>
      <div class="qr-flash-term" lang="${lang}">${esc(card.term)}</div>
      <details><summary>${k === "mistake" ? "Show the fix" : "Show meaning"}</summary><div>${esc(card.translation)}</div>${card.note ? `<div class="qr-muted">${esc(card.note)}</div>` : ""}${card.example ? `<div class="qr-muted">${esc(card.example)}</div>` : ""}</details>
      <div class="qr-row qr-wrap">${[["Forgot", 0], ["Hard", 1], ["Good", 2], ["Easy", 3]].map(([l, g]) => `<button class="qr-btn qr-sm" data-act="${act}" data-id="${card.id}" data-grade="${g}">${l}</button>`).join("")}
        ${sayTxt ? sayBtn(speechOf(sayTxt), lang) : ""}</div></div>`;
  }
  function skillsHTML() {
    const sk = state.skills;
    if (!sk) return '<div class="qr-muted">Loading…</div>';
    const names = { listen: "Listening", speak: "Speaking", read: "Reading", write: "Writing" };
    return ["de", "en"].map((l) => {
      const x = sk[l] || {}, L = LANG_NAMES[l];
      return `<div class="qr-skillset"><div class="qr-skill-head"><b>${L}</b><span class="qr-badge" title="Level">${esc(x.level || "-")}</span></div>
        ${Object.entries(names).map(([k, n]) => { const v = Math.max(0, Math.min(100, Math.round(Number(x[k]) || 0)));
          return `<div class="qr-skill"><span>${n}</span><div class="qr-sbar" role="progressbar" aria-label="${n} (${L})" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${v}"><i style="width:${v}%"></i></div><b>${v}</b></div>`; }).join("")}</div>`;
    }).join("");
  }
  function chHTML() {
    const ch = state.ch;
    if (!ch) return "";
    if (ch.loading) return '<div class="qr-ch qr-muted">Picking a line from the story…</div>';
    if (ch.error) return `<div class="qr-ch"><div class="qr-muted">${esc(ch.error)}</div>
      <div class="qr-row"><button class="qr-btn qr-sm" data-act="ch-start" data-lang="${ch.lang === "en" ? "en" : "de"}">${icon("refresh")}Try again</button></div></div>`;
    const q = ch.q || {}, lang = q.lang === "en" ? "en" : "de", L = LANG_NAMES[lang], r = ch.result;
    if (!r) return `<div class="qr-ch"><div class="qr-help">Write this in ${L}:</div><div class="qr-ch-prompt" lang="id">${esc(q.prompt_id)}</div>
      <textarea class="qr-ch-answer" rows="2" lang="${lang}" placeholder="Your ${L} version" aria-label="Your answer in ${L}">${esc(ch.answer || "")}</textarea>
      ${ch.checkErr ? `<div class="qr-muted" role="status">${esc(ch.checkErr)}</div>` : ""}
      <div class="qr-row qr-wrap"><button class="qr-btn qr-sm qr-primary" data-act="ch-check" ${ch.checking ? "disabled" : ""}>${ch.checking ? "Checking…" : "Check"}</button>
        <button class="qr-btn qr-sm" data-act="ch-start" data-lang="${lang}">Another line</button></div></div>`;
    const sc = Math.max(0, Math.min(100, Math.round(Number(r.score) || 0)));
    return `<div class="qr-ch qr-ch-result"><div class="qr-help">${L}, from the Indonesian:</div><div class="qr-ch-prompt" lang="id">${esc(q.prompt_id)}</div>
      <div class="qr-score ${sc >= 80 ? "ok" : sc >= 50 ? "mid" : "low"}"><b>${sc}</b><span>/100</span></div>
      <div class="qr-corr-row"><span class="qr-corr-k">You wrote</span><span lang="${lang}">${Array.isArray(r.diff) && r.diff.length ? diffHTML(r.diff) : esc(r.original || ch.answer || "")}</span></div>
      ${corrBody(r, "ch", 0)}
      ${r.ref ? `<div class="qr-corr-row"><span class="qr-corr-k">In the story</span><span lang="${lang}">${esc(r.ref)}${sayBtn(speechOf(r.ref), lang)}</span></div>` : ""}
      <div class="qr-row"><button class="qr-btn qr-sm qr-primary" data-act="ch-start" data-lang="${lang}">${icon("target")}Next challenge</button></div></div>`;
  }
  function sttStatusHTML() {
    const st = get("server").stt || {}, s = st.state || "missing";
    if (s === "ready") return `<i class="qr-dot ok"></i><span>Whisper ready${st.model ? ` · ${esc(st.model)}` : ""}${st.device ? ` · ${esc(st.device)}` : ""}</span>`;
    if (s === "installing") return '<i class="qr-dot wait"></i><span>Installing Whisper…</span>';
    if (s === "error") return `<i class="qr-dot bad"></i><span>Whisper failed${st.error ? `: ${esc(st.error)}` : ""}</span><button class="qr-btn qr-sm" data-act="stt-install">${icon("download")}Try again</button>`;
    return `<i class="qr-dot"></i><span>Whisper is not installed.</span><button class="qr-btn qr-sm" data-act="stt-install">${icon("download")}Install</button>`;
  }
  function learnSettingsHTML(s) {
    const rate = Number(s.tts_rate) || 1, eng = s.stt_engine === "whisper" ? "whisper" : "browser";
    const rates = [[0.7, "Slow (0.7×)"], [1, "Normal (1×)"]];
    if (!rates.some(([r]) => r === rate)) rates.push([rate, `${rate}×`]);
    const chk = (k, on, label) => `<label class="qr-check"><input type="checkbox" data-set="${k}" ${on ? "checked" : ""}> ${label}</label>`;
    return `<section><h4>Listening and speaking</h4>
      <label>Speech speed<select data-set="tts_rate" data-num>${rates.map(([r, l]) => `<option value="${r}" ${r === rate ? "selected" : ""}>${l}</option>`).join("")}</select></label>
      ${chk("listen_first", !!s.listen_first, "Listen first: German lines stay blurred until you play or tap them")}
      <label class="qr-check"><input type="checkbox" class="qr-lc-pref" ${cardOn() ? "checked" : ""}> Line card: point at or tap a German line for its meaning, word order and practice</label>
      <label>Speech recognition<select data-set="stt_engine"><option value="browser" ${eng === "browser" ? "selected" : ""}>Browser</option><option value="whisper" ${eng === "whisper" ? "selected" : ""}>Whisper (runs next to the model)</option></select></label>
      ${eng === "browser" ? `<div class="qr-help qr-stt-note">${icon("globe")}<span>Browser speech recognition (Chrome, Edge) sends your recording to Google to turn it into text. Whisper keeps it on your own server.</span></div>` : ""}
      <div class="qr-stt">${sttStatusHTML()}</div>
      <label>Dictation language (the microphone by the message box)<select class="qr-dlang"><option value="de" ${dictLang() === "de" ? "selected" : ""}>German</option><option value="en" ${dictLang() === "en" ? "selected" : ""}>English</option></select></label></section>
      <section><h4>While you play</h4>
      ${chk("learn_correct", s.learn_correct !== false, "Correct my German and English messages")}
      ${chk("learn_wo", s.learn_wo !== false, "Prepare the word order of new German lines in the background")}
      ${chk("learn_vocab", s.learn_vocab !== false, "Add new German words to the deck")}
      ${chk("cloze", !!s.cloze, "Cloze: hide one word in each German line to fill in")}</section>`;
  }

  // ---------- learning: 5-minute session ----------
  // Due cards, then up to 3 story lines (listen, read, shadow), then the shadow line.
  function sessStart(d) {
    const steps = [];
    (d.due || []).forEach((c) => steps.push({ t: "card", c }));
    (d.lines || []).forEach((l) => steps.push({ t: "line", l }));
    if (d.shadow && d.shadow.text) steps.push({ t: "shadow", s: d.shadow });
    state.sess = { steps, i: 0, show: false, graded: 0, heard: new Set(), score: null, cards: (d.due || []).length };
    sessRender();
  }
  function sessRender() {
    const S = state.sess;
    if (!S) return;
    if (state.rec && state.rec.box && modal.contains(state.rec.box)) stopRec(true);
    const n = S.steps.length, st = S.steps[S.i];
    const prog = `<div class="qr-sess-prog"><div class="qr-sbar" role="progressbar" aria-label="Session progress" aria-valuemin="0" aria-valuemax="${n}" aria-valuenow="${S.i}"><i style="width:${n ? Math.round((100 * S.i) / n) : 100}%"></i></div>
      <span class="qr-muted">${st ? `${S.i + 1} / ${n}` : "Done"}</span></div>`;
    const mean = (l) => `${l.en ? `<div class="qr-lc-mean"><span class="qr-lc-tag">EN</span><span>${esc(l.en)}</span></div>` : ""}${l.id ? `<div class="qr-lc-mean"><span class="qr-lc-tag">ID</span><span lang="id">${esc(l.id)}</span></div>` : ""}`;
    let body;
    if (!n) body = '<p>Nothing to practise yet: no cards are due and the story has no German lines. Play a few turns first.</p>';
    else if (!st) body = `<p><b>Session done.</b></p><p class="qr-muted">${S.graded} ${S.graded === 1 ? "card" : "cards"} reviewed · ${S.heard.size} ${S.heard.size === 1 ? "line" : "lines"} listened to${S.score !== null ? ` · shadowing ${S.score}/100` : ""}</p>
      <button type="button" class="qr-btn qr-primary" data-act="close-modal">Close</button>`;
    else if (st.t === "card") body = `<div class="qr-help">Card ${S.i + 1} of ${S.cards}</div>${flashHTML(st.c, "ss-grade")}`;
    else if (st.t === "line") body = `<div class="qr-help">Listen first. Then show the text and its meaning, and shadow it.</div>
      <div class="qr-sess-line ${S.show ? "" : "veil"}" lang="de" ${S.show ? "" : 'aria-hidden="true"'}>${esc(st.l.text)}</div>
      <div class="qr-row qr-wrap"><button type="button" class="qr-btn qr-sm qr-primary" data-act="ss-listen" aria-label="Listen to the line">${icon("volume")}Listen</button>
        <button type="button" class="qr-btn qr-sm" data-act="ss-show" aria-label="${S.show ? "Hide the text" : "Show the text"}">${S.show ? "Hide text" : "Show text"}</button>
        <button type="button" class="qr-btn qr-sm" data-act="ss-next" aria-label="Next step">Next${icon("right")}</button></div>
      ${S.show ? `${mean(st.l)}${shadowHTML(st.l.text, "de", "")}` : ""}`;
    else body = `<div class="qr-help">Last step: shadow this line.</div>${shadowHTML(st.s.text, st.s.lang === "en" ? "en" : "de", "")}
      <div class="qr-row"><button type="button" class="qr-btn qr-sm" data-act="ss-next" aria-label="Finish the session">Finish${icon("right")}</button></div>`;
    openModal("5-minute session", prog + body, { kind: "session" });
  }


  // ---------- game mode (chat setting learn_game): play, never school ----------
  // The reader's level (a band per language), quests the story offers, phrase chips sized to the band, the words
  // collected with a rarity, the daily five, a boss (a voicemail) that opens the next band when the bar is full, and badges. Celebrations are small and pass by
  // on their own: they never take focus or block typing. Everything the model or a card wrote is escaped.
  const BANDS = [["A0", 0, 10], ["A1", 10, 25], ["A2", 25, 45], ["B1", 45, 65], ["B2", 65, 85], ["C1", 85, 100]];
  const BAND_NAMES = { A0: "Starter", A1: "Beginner", A2: "Explorer", B1: "Talker", B2: "Storyteller", C1: "Native-like" };
  const RARITY = [["common", "Common"], ["uncommon", "Uncommon"], ["rare", "Rare"], ["epic", "Epic"], ["unknown", "Unsorted"]];
  const rarityOf = (w) => (["common", "uncommon", "rare", "epic"].includes(w && w.rarity) ? w.rarity : "unknown");
  const gameOn = () => { const g = state.game, c = get("chat"); return !!(g && g.on && c.id && g.chat_id === c.id && storyChat()); };
  const gameLang = () => ((state.game && state.game.lang) === "en" ? "en" : "de");
  const gReader = () => (state.game && state.game.reader) || {};
  const lowBand = () => ["A0", "A1", "A2"].includes(gReader().band);
  const chunkBy = (cid) => ((state.game && state.game.chunks) || []).find((c) => c.id === cid);
  function askGame() { if (get("chat").id && storyChat()) ask("game", "game"); }
  // the collection is asked for once the Learn tab shows the game (and again after a new word)
  function wantColl() {
    if (!gameOn() || drawer.hidden || state.tab !== "learn" || state.coll || state.collWait) return;
    state.collWait = true;
    ask("collection", "collection", { lang: gameLang() });
  }
  // ---- what the reader inserts (phrase chips, writing help, a drafted reply) is not their own writing ----
  const insList = () => { const k = String(get("chat").id || ""); if (!state.ins.has(k)) state.ins.set(k, []); return state.ins.get(k); };
  function addInserted(...texts) {
    const l = insList();
    for (const t of texts) {
      // a phrase with a slot goes as its fixed parts: what the reader puts in the slot is theirs
      for (const p of String(t || "").split("___").map((x) => x.replace(/\s+/g, " ").trim()).filter((x) => /\p{L}/u.test(x))) if (!l.includes(p)) l.push(p);
    }
    if (l.length > 20) l.splice(0, l.length - 20);
  }
  // a phrase goes in at the caret; its ___ slot comes selected, so typing fills it
  function insertAtCaret(text) {
    const t = String(text || "").trim();
    if (!t) return;
    const v = input.value;
    const s = Number.isInteger(input.selectionStart) ? input.selectionStart : v.length;
    const e2 = Number.isInteger(input.selectionEnd) ? Math.max(s, input.selectionEnd) : s;
    let before = v.slice(0, s), after = v.slice(e2);
    if (before && !/\s$/.test(before)) before += " ";
    if (after && !/^[\s.,!?;:)]/.test(after)) after = ` ${after}`;
    input.value = before + t + after;
    const slot = t.indexOf("___"), at = before.length + (slot >= 0 ? slot : t.length);
    input.focus({ preventScroll: true });
    input.setSelectionRange(at, slot >= 0 ? at + 3 : at);
    grow();
    const cid = get("chat").id;
    if (cid) { drafts.set(String(cid), input.value); clearTimeout(draftTimer); draftTimer = setTimeout(() => saveDraft(cid, input.value), 400); }
    addInserted(t);
  }
  function chunkChip(ch) {
    const tip = [ch.en ? `EN: ${ch.en}` : "", ch.id_ ? `ID: ${ch.id_}` : ""].filter(Boolean).join(" · ");
    return `<button type="button" class="qr-phrase${ch.mastered ? " done" : ""}" data-act="chunk" data-text="${esc(ch.text)}" title="${esc(tip)}"
      aria-label="Insert ${esc(ch.text)}${tip ? ` (${esc(tip)})` : ""}"><span lang="${gameLang()}">${esc(ch.text)}</span>${ch.mastered ? icon("check") : ""}</button>`;
  }
  // ---- chat view: the quest strip and the phrase bar above the message box ----
  const questMin = () => prefNow("qr-qmin", "0") === "1";
  // a quest's language as a small text badge (DE, EN); a builder quest's model sentence behind "Show example"
  const qLangOf = (q) => (q && ["de", "en"].includes(q.lang) ? q.lang : gameLang());
  const qLangBadge = (q) => { const l = qLangOf(q);
    return `<span class="qr-badge qr-qlang" aria-hidden="true">${l.toUpperCase()}</span><span class="qr-sr">${esc(LANG_NAMES[l] || l)} quest: </span>`; };
  const exampleHTML = (q, where) => (q && q.kind === "builder" && q.example ? `<details class="qr-qex" data-key="qex-${where}-${esc(q.id)}" ${state.open.has(`qex-${where}-${q.id}`) ? "open" : ""}>
    <summary>Show example</summary><div class="qr-qex-t" lang="en">${esc(q.example)}</div></details>` : "");
  // the planner's reason for a quest (one plain line), and what its form asks for
  const questWhy = (q) => (q && q.reason ? `<div class="qr-quest-why"><span class="qr-quest-why-k">Why this quest?</span> ${esc(q.reason)}</div>` : "");
  const FORM_NOTE = { phrase: "Answer with a phrase: a phrase chip counts.", speak: "Say it out loud first, then write it." };
  const formNote = (q) => (q && FORM_NOTE[q.form] ? `<div class="qr-quest-form">${esc(FORM_NOTE[q.form])}</div>` : "");
  const activeQuest = (qid) => ((state.game && state.game.quests && state.game.quests.active) || []).find((x) => x.id === qid);
  // a comprehension quest (Pick the meaning, Listen and pick): the line (or a Listen button, the line folded away) and
  // three meanings to pick from, judged without the model
  function pickHTML(q, where) {
    if (!q || q.kind !== "pick") return "";
    const opts = Array.isArray(q.options) ? q.options.map(String) : [], lang = qLangOf(q), wait = state.pickWait === q.id;
    const key = `qline-${where}-${q.id}`;
    const line = q.form === "listen"
      ? `<div class="qr-row qr-wrap qr-pick-l"><button type="button" class="qr-btn qr-sm" data-act="quest-listen" data-qid="${esc(q.id)}" aria-label="Listen to the line">${icon("volume")}Listen</button>
        <details class="qr-pick-show" data-key="${esc(key)}" ${state.open.has(key) ? "open" : ""}><summary>Show the line</summary><div class="qr-pick-line" lang="${lang}">${esc(q.phrase || "")}</div></details></div>`
      : `<div class="qr-pick-line" lang="${lang}">${esc(q.phrase || "")}</div>`;
    return `<div class="qr-pick">${line}<div class="qr-pick-opts" role="group" aria-label="What does it mean?">${opts.map((o, i) =>
      `<button type="button" class="qr-btn qr-sm qr-pick-o" data-act="quest-pick" data-qid="${esc(q.id)}" data-i="${i}" lang="en" ${wait ? 'aria-disabled="true"' : ""}>${esc(o)}</button>`).join("")}</div>
      ${wait ? '<div class="qr-muted" role="status">Checking…</div>' : ""}</div>`;
  }
  function renderQuest() {
    const box = $(".qr-quest");
    const qs = gameOn() ? ((state.game.quests || {}).active || []) : [];
    box.hidden = !qs.length;
    if (!qs.length) { box.innerHTML = ""; return; }
    const min = questMin();
    box.classList.toggle("min", min);
    const head = `<div class="qr-quest-head">${icon("flag")}<span class="qr-quest-k">Quest</span>${qLangBadge(qs[0])}<b>${esc(qs[0].title)}</b>${qs.length > 1 ? `<span class="qr-muted">+${qs.length - 1}</span>` : ""}
      <button type="button" class="qr-icon qr-xs qr-quest-tog" data-act="quest-min" aria-expanded="${!min}" title="${min ? "Show the quest" : "Hide the quest details"}" aria-label="${min ? "Show the quest" : "Hide the quest details"}">${icon("down")}</button></div>`;
    box.innerHTML = head + (min ? "" : qs.map((q, i) => {
      const hints = (q.hint_chunks || []).map(chunkBy).filter(Boolean);
      return `<div class="qr-quest-row">${i ? `<b class="qr-quest-t2">${qLangBadge(q)}${esc(q.title)}</b>` : ""}<div class="qr-quest-goal">${esc(q.goal)}</div>${questWhy(q)}${formNote(q)}${pickHTML(q, "s")}${exampleHTML(q, "s")}
        ${hints.length ? `<div class="qr-quest-hints" role="group" aria-label="Phrases for this quest">${hints.map(chunkChip).join("")}</div>` : ""}
        <div class="qr-quest-acts">${questClaimBtn(q)}${questBadBtn(q)}</div></div>`;
    }).join(""));
  }
  function renderPhrases() {
    const box = $(".qr-phrases");
    // the quest strip, when open, shows its own phrases
    const shown = new Set(gameOn() && !questMin() ? ((state.game.quests || {}).active || []).flatMap((q) => q.hint_chunks || []) : []);
    const chs = gameOn() && lowBand() ? (state.game.chunks || []).filter((c) => !shown.has(c.id)) : [];
    box.hidden = !chs.length;
    box.innerHTML = chs.length ? `<span class="qr-phr-k">${icon("sparkles")}Try</span>${chs.map(chunkChip).join("")}` : "";
  }
  // ---- celebrations: small, they pass by on their own ----
  function cheer(cls, title, sub = "", ic = "sparkles", big = false) {
    const box = $(".qr-cheers"), n = document.createElement("div");
    n.className = `qr-cheer ${cls}${big ? " big" : ""}`;
    n.innerHTML = `<span class="qr-cheer-i">${icon(ic)}</span><span class="qr-cheer-t"><b>${esc(title)}</b>${sub ? `<small>${esc(sub)}</small>` : ""}</span>`;
    n.addEventListener("click", () => n.remove());
    box.appendChild(n);
    while (box.children.length > 4) box.firstElementChild.remove();
    setTimeout(() => n.remove(), big ? 6500 : 4500);
  }
  function xpFloat(gain) {
    const g = Number(gain) || 0;
    if (g <= 0) return;
    const n = document.createElement("span");
    n.className = "qr-xp";
    n.setAttribute("aria-hidden", "true");
    n.textContent = `+${g < 0.1 ? g.toFixed(2) : g.toFixed(1)}`;
    $(".qr-composer").appendChild(n);
    setTimeout(() => n.remove(), 1800);
  }
  function onGameEvent(ev) {
    const L = LANG_NAMES[ev.lang] || "";
    const q = ev.quest || {};
    switch (ev.type) {
      case "level_up": cheer("qr-cheer-level", `Level up! ${L ? `${L} ` : ""}${ev.band || ""}`.trim(), BAND_NAMES[ev.band] ? `${BAND_NAMES[ev.band]} now. The story's ${L || "language"} grows with you.` : "", "trophy", true); break;
      case "quest_done": cheer("qr-cheer-quest", `Quest done: ${q.title || ""}`, ev.why || "Nice one.", "flag"); break;
      case "quest_new": cheer("qr-cheer-new", `New quest: ${q.title || ""}`, q.goal || "", "target"); break;
      case "quest_missed": cheer("qr-cheer-fix", "Not this time", q.why || "", "flag"); break;  // a comprehension quest: the meaning, nothing lost
      case "quest_fix":  // the correction looked at a builder quest's sentence (unchecked: the XP float says enough)
        if (ev.right && ev.checked) cheer("qr-cheer-quest", "And it's right!", `${q.title || ""} ✓`, "check");
        else if (!ev.right && ev.fix) cheer("qr-cheer-fix", `Almost! ${q.title || ""}`.trim(), String(ev.fix).replace(/^Almost! /, ""), "flag");
        break;
      case "new_word": {
        const r = rarityOf(ev);
        if (r !== "rare" && r !== "epic") break;
        cheer(`qr-cheer-word r-${r}`, `${r === "epic" ? "Epic" : "Rare"} word: ${ev.term || ""}`, "Added to your collection.", "star");
        state.coll = null; wantColl();
        break; }
      case "badge": cheer("qr-cheer-badge", `Badge: ${ev.title || ""}`, ev.desc || "", "trophy"); break;
      case "boss_passed": cheer("qr-cheer-boss", "Boss beaten!", `${Number(ev.score) || 0}/100${ev.band ? ` · ${L ? `${L} ` : ""}${ev.band}` : ""}`, "trophy", true); break;
      case "star": { const n = Math.max(0, Math.min(5, Number(ev.stars) || 0));
        cheer("qr-cheer-star", n >= 5 ? "Five stars!" : `Star ${n} of 5`, `${L ? `${L} ` : ""}${ev.band || ""}${n >= 5 ? ": the bar is full." : ". Keep going!"}`, "star"); break; }
      case "boss_ready": cheer("qr-cheer-boss", "Boss unlocked!", `Your ${L || "level"} bar is full. Beat the boss in Play to reach ${ev.next_band || "the next level"}.`, "phone", true); break;
      case "quality_test": {  // progress, no celebration; the game panel follows
        const t = qtOf(state.game);
        if (t) { t.done = Number(ev.done) || 0; t.total = Number(ev.total) || t.total; if (ev.finished) { t.running = false; t.stopped = !!ev.stopped; } else t.running = true; }
        if (ev.finished) { state.qtStop = false; toast(ev.stopped ? "The quality test stopped. What it made so far is in Quality checks." : "The quality test is done. See Quality checks."); }
        renderPlay();
        break; }
      case "bench": {  // progress, no celebration; the game panel follows
        const b = benchOf(state.game), r = benchRuns(state.game).find((x) => x.id === ev.id);
        if (r) { r.done = Number(ev.done) || 0; r.total = Number(ev.total) || r.total; r.running = !ev.finished; if (ev.finished) r.stopped = !!ev.stopped; }
        if (b) { b.running = !ev.finished; b.current = ev.finished ? null : ev.id || b.current; }
        state.benchProg = ev.finished ? null : { done: Number(ev.done) || 0, total: Number(ev.total) || 0 };  // before the run is in the panel
        if (ev.finished) { state.benchStop = false; toast(ev.stopped ? "The bench stopped. Its numbers so far are in Quality checks." : "The bench is done. See Quality checks."); }
        renderPlay();
        break; }
      case "xp":
        xpFloat(ev.gain);
        if (ev.reader && state.game) {
          const lang = ev.lang || state.game.lang;
          if (lang === state.game.lang) state.game.reader = ev.reader;
          if (state.game.readers && typeof state.game.readers === "object") state.game.readers[lang] = ev.reader;
          renderPlay();
        }
        break;
      default: break;
    }
  }
  // ---- the Learn tab's Play section ----
  const pct = (x) => Math.max(0, Math.min(100, Math.round((Number(x) || 0) * 100)));
  const daysFrom = (t) => {
    const s = Number(t) - Date.now() / 1000;
    if (!(s > 0)) return "";
    const h = Math.ceil(s / 3600);
    return h < 24 ? `in ${h} ${h === 1 ? "hour" : "hours"}` : `in ${Math.ceil(h / 24)} ${Math.ceil(h / 24) === 1 ? "day" : "days"}`;
  };
  // one card per language the game levels: band, five stars, the bar, the boss when the bar is full, the level by hand
  const CARD_NAMES = { de: "Deutsch", en: "English" };
  const starsHTML = (n) => { const k = Math.max(0, Math.min(5, Math.round(Number(n) || 0)));
    return `<span class="qr-stars" role="img" aria-label="${k} of 5 stars">${[0, 1, 2, 3, 4].map((i) => `<span class="qr-star${i < k ? " on" : ""}">${icon("star")}</span>`).join("")}</span>`; };
  function gameLangs(g) {
    const ls = [g.lang === "en" ? "en" : "de"];
    if (g.en_on && ls[0] !== "en") ls.push("en");
    return ls;
  }
  const readerOf = (g, lang) => ((g.readers || {})[lang]) || (lang === g.lang ? g.reader : null) || {};
  const bossOf = (g, lang) => ((g.bosses || {})[lang]) || (lang === g.lang ? g.boss : null) || {};
  function bossLineHTML(b, r, lang) {
    const L = LANG_NAMES[lang] || "German", when = b.next_at ? daysFrom(b.next_at) : "";
    const wait = state.bossWait && state.bossLang === lang;
    const start = `<div class="qr-row"><button type="button" class="qr-btn qr-sm qr-primary" data-act="boss-start" data-lang="${lang}" ${state.bossWait ? "disabled" : ""}
      aria-label="Start the ${esc(L)} boss">${icon("play")}${wait ? "Recording the voicemail…" : "Start"}</button></div>`;
    let body;
    if (b.ready && b.next_band) body = `<span>Bar full: beat the boss to reach ${esc(b.next_band)}</span>`;
    else if (b.ready) body = "<span>A practice voicemail is waiting.</span>";
    else if (b.full && b.next_band) body = `<span class="qr-muted">Bar full. The boss is back ${esc(when || "soon")}.</span>`;
    else if (!b.next_band && !r.next_band) body = `<span class="qr-muted">Top level. The next practice voicemail comes ${esc(when || "soon")}.</span>`;
    else body = `<span class="qr-muted">Fill the bar to meet the boss for ${esc(b.next_band || r.next_band || "")}.</span>`;
    // a long session or many misses lately: a friendly line (it never blocks anything), on the first card only
    const tired = lang === gameLangs(state.game || {})[0] ? String(planOf(state.game).tired_line || "") : "";
    return `<div class="qr-gboss" data-lang="${lang}"><div class="qr-gboss-l">${icon("phone")}${body}${b.ready ? '<span class="qr-badge qr-ready">Ready</span>' : ""}</div>${b.ready ? start : ""}
      ${tired ? `<div class="qr-tired">${icon("clock")}<span>${esc(tired)}</span></div>` : ""}</div>`;
  }
  // the planner's state in the game panel: goals, tiredness, the quick question switch
  const planOf = (g) => (g && g.plan && typeof g.plan === "object" ? g.plan : {});
  function readerCardHTML(g, lang) {
    const r = readerOf(g, lang), b = bossOf(g, lang), L = LANG_NAMES[lang] || "German", p = pct(r.progress), band = r.band || "A0";
    const val = Number(r.value) || 0;
    return `<div class="qr-gcard qr-reader${r.full ? " full" : ""}" data-lang="${lang}">
      <div class="qr-reader-top"><span class="qr-band" aria-hidden="true">${esc(band)}</span>
        <div class="qr-reader-name"><b>${esc(CARD_NAMES[lang] || L)} <span class="qr-muted">${esc(BAND_NAMES[band] || r.label || band)}</span></b>
          <span class="qr-muted">${r.next_band ? (r.full ? `Bar full · next: ${esc(r.next_band)}` : `${p}% of the way to ${esc(r.next_band)}`) : "top level"}</span></div></div>
      ${starsHTML(r.stars)}
      <div class="qr-sbar qr-reader-bar" role="progressbar" aria-label="Your ${esc(L)} level ${esc(band)}: progress to ${esc(r.next_band || "the top")}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${p}"><i style="width:${p}%"></i></div>
      ${bossLineHTML(b, r, lang)}
      <div class="qr-row qr-wrap qr-reader-ctl"><label class="qr-inline">My level<select class="qr-reader-sel" data-lang="${lang}" aria-label="My ${esc(L)} level">${BANDS.map(([bb, lo, hi]) =>
        `<option value="${(lo + hi) / 2}" ${bb === band ? "selected" : ""}>${bb} ${BAND_NAMES[bb]}</option>`).join("")}</select></label>
        <button type="button" class="qr-btn qr-sm" data-act="g-adjust" data-dir="easier" data-lang="${lang}" aria-label="Too hard: simpler ${esc(L)} from the next reply">Too hard</button>
        <button type="button" class="qr-btn qr-sm" data-act="g-adjust" data-dir="harder" data-lang="${lang}" aria-label="Too easy: a bit more ${esc(L)} from the next reply">Too easy</button></div>
      <div class="qr-help">${Math.round(val)}/100. Your own ${esc(L)} fills the bar; a full bar brings the boss, and beating it opens the next level.</div></div>`;
  }
  const readersHTML = (g) => `<div class="qr-readers">${gameLangs(g).map((l) => readerCardHTML(g, l)).join("")}</div>`;
  // "Bad quest": the quest makes no sense or does not fit; it goes and a new one comes at once
  const questBadBtn = (q) => `<button type="button" class="qr-btn qr-sm qr-quest-bad" data-act="quest-bad" data-qid="${esc(q.id)}" ${state.questWait ? "disabled" : ""}
    title="This quest makes no sense or does not fit: get another one" aria-label="Bad quest: ${esc(q.title)}. Get another one">Bad quest</button>`;
  // "I did use it": the reader says a builder quest's sentence is there and the check missed it (the model looks)
  const questClaimBtn = (q) => (q && q.kind === "builder" ? `<button type="button" class="qr-linkbtn qr-quest-claim" data-act="quest-claim" data-qid="${esc(q.id)}" ${state.claimWait ? 'aria-disabled="true"' : ""}
    title="You used it and the game missed it? Check your last messages" aria-label="I did use it: check my last messages for ${esc(q.title)}">${state.claimWait && state.claimQid === q.id ? "Checking…" : "I did use it"}</button>` : "");
  // what the quality checks caught (game_state quality), in words
  const GATE_TEXT = {
    boss_wrong_key: ["wrong answer key caught", "wrong answer keys caught"],
    boss_match: ["boss question answered by matching words set aside", "boss questions answered by matching words set aside"],
    boss_guessable: ["guessable boss question set aside", "guessable boss questions set aside"],
    boss_options: ["boss question with repeated options dropped", "boss questions with repeated options dropped"],
    boss_level: ["voicemail too hard for the level, written again", "voicemails too hard for the level, written again"],
    boss_failed: ["boss that could not be made well", "bosses that could not be made well"],
    boss_dispute: ["boss answer you marked right", "boss answers you marked right"],
    quest_similar: ["repeated quest skipped", "repeated quests skipped"],
    quest_off_scene: ["quest that did not fit the scene skipped", "quests that did not fit the scene skipped"],
    quest_template: ["quest made from a phrase instead", "quests made from a phrase instead"],
    quest_bad: ["quest you marked bad", "quests you marked bad"],
    judge_no_quote: ["quest not counted without your own words", "quests not counted without your own words"],
    rarity_list: ["word rarity taken from the word list", "word rarities taken from the word list"],
    hard_word_dropped: ["everyday word not shown as hard", "everyday words not shown as hard"],
    story_too_much_german: ["reply with too much {L} for your level", "replies with too much {L} for your level"],
    builder_short: ["sentence too short to count for a quest", "sentences too short to count for a quest"],
    builder_copy: ["copied sentence that did not count", "copied sentences that did not count"],
    builder_typo_fixed: ["small typo in a quest word forgiven", "small typos in quest words forgiven"],
    builder_claim_ok: ["quest the check missed, found when you asked", "quests the check missed, found when you asked"],
    builder_claim_no: ["quest check you asked for, not found yet", "quest checks you asked for, not found yet"],
    quiz_shape: ["quick question in a broken form dropped", "quick questions in a broken form dropped"],
    quiz_quote: ["quick question without a line from the reply dropped", "quick questions without a line from the reply dropped"],
    quiz_options: ["quick question with repeated options dropped", "quick questions with repeated options dropped"],
    quiz_match: ["quick question whose answer did not fit the line dropped", "quick questions whose answer did not fit the line dropped"],
  };
  function gateText(k, n, L) {
    const lab = GATE_TEXT[k] || [String(k).replace(/_/g, " "), String(k).replace(/_/g, " ")];
    return `${fmtN(n)} ${(n === 1 ? lab[0] : lab[1]).replace("{L}", L)}`;
  }
  function qualityHTML(g) {
    const q = g.quality && typeof g.quality === "object" ? g.quality : {}, L = LANG_NAMES[g.lang] || "German";
    const rows = Object.entries(q).map(([k, n]) => [k, Math.max(0, Math.round(Number(n) || 0))]).filter(([, n]) => n > 0)
      .sort((a, b) => b[1] - a[1]);
    const t = qtOf(g), run = qtRunning(g), nm = missesOf(g).length;
    const bc = benchRunning(g) ? benchCur(g) : null;
    const line = run ? `Quality test ${qtProgress(t)}` : bc ? `Bench ${fmtN(bc.done)}/${fmtN(bc.total)}` : rows.length ? rows.slice(0, 2).map(([k, n]) => gateText(k, n, L)).join(", ") + (rows.length > 2 ? "…" : "") : "Nothing caught yet";
    const bad = Array.isArray(g.bad) ? g.bad.filter((x) => x && typeof x === "object").slice(-5).reverse() : [];
    return `<details class="qr-gquality" data-key="g-quality" ${state.open.has("g-quality") ? "open" : ""}><summary>${icon("right", "qr-sum-i")}<b>Quality checks</b><span class="qr-muted">${esc(line)}</span></summary>
      <div class="qr-help">What the game caught before it reached you: a mistake of the model means another try or something simpler, never a penalty.</div>
      ${rows.length ? `<ul class="qr-gq-list">${rows.map(([k, n]) => `<li>${esc(gateText(k, n, L))}</li>`).join("")}</ul>` : ""}
      ${bad.length ? `<div class="qr-help">You marked lately:</div><ul class="qr-gq-list">${bad.map((x) => `<li>${x.kind === "quest" ? "Quest" : "Boss answer"}: ${esc(x.text || "")}</li>`).join("")}</ul>` : ""}
      ${nm ? `<div class="qr-row qr-wrap qr-gq-miss"><span>${fmtN(nm)} ${nm === 1 ? "sentence" : "sentences"} the quest check missed</span>
        <button type="button" class="qr-btn qr-sm" data-act="copy-misses" aria-label="Copy the ${fmtN(nm)} missed ${nm === 1 ? "sentence" : "sentences"} as JSON lines">Copy misses</button></div>` : ""}
      ${qtHTML(g)}${benchHTML(g)}${promptsHTML(g)}${tuningHTML(g)}</details>`;
  }
  // ---- the quality test: the real model makes bosses and quests in the background; nothing goes into the game ----
  const QT_ROUNDS = 10;
  const qtOf = (g) => (g && g.quality_test && typeof g.quality_test === "object" ? g.quality_test : null);
  const qtRunning = (g) => { const t = qtOf(g); return !!(state.qtWait || (t && t.running)); };
  const qtProgress = (t) => `${fmtN(Math.max(0, Number(t && t.done) || 0))}/${fmtN(Math.max(0, Number(t && t.total) || 0))}`;
  const trLabel = (l) => (l === "id" ? "Arti (Indonesia)" : "In English");
  const qtNum = (x) => esc(String(Number.isFinite(Number(x)) ? Number(x) : 0));
  function qtTopGates(gs, L) {
    const top = Object.entries(gs && typeof gs === "object" ? gs : {}).map(([k, n]) => [k, Math.max(0, Math.round(Number(n) || 0))])
      .filter(([, n]) => n > 0).sort((a, b) => b[1] - a[1]).slice(0, 3);
    return top.length ? top.map(([k, n]) => esc(gateText(k, n, L))).join("; ") : "None";
  }
  function qtTableHTML(lang, s) {
    const L = LANG_NAMES[lang] || String(lang), Q = s.quests && typeof s.quests === "object" ? s.quests : null;
    const row = (k, v) => `<tr><th scope="row">${k}</th><td>${v}</td></tr>`;
    return `<table class="qr-qt-t"><caption>${esc(L)}</caption><tbody>
      ${row("Bosses made", qtNum(s.made))}${row("Failed", qtNum(s.failed))}${row("Avg tries", qtNum(s.avg_tries))}${row("Avg seconds", qtNum(s.avg_seconds))}
      ${row("Top checks", qtTopGates(s.gates, L))}
      ${Q ? row("Quests", `${qtNum(Q.rounds)} rounds: ${qtNum(Q.picked)} from the model, ${qtNum(Q.template)} from a phrase, ${qtNum(Q.none)} none; ${qtNum(Q.avg_candidates)} ideas and ${qtNum(Q.avg_seconds)} s each`)
        + row("Quest checks", qtTopGates(Q.gates, L)) : ""}</tbody></table>`;
  }
  function qtSampleHTML(x) {
    const lang = x.lang === "en" ? "en" : "de", trl = x.tr_lang === "id" ? "id" : "en";
    const qs = Array.isArray(x.questions) ? x.questions.filter((q) => q && typeof q === "object") : [];
    return `<div class="qr-qt-sb"><div class="qr-qt-sh"><span class="qr-badge">${lang.toUpperCase()}</span> <b>${esc(x.from || "Someone")}</b></div>
      <div class="qr-qt-st" lang="${lang}">${esc(x.text || "")}</div>
      ${x.tr ? `<div class="qr-qt-tr"><span class="qr-qt-k">${trLabel(trl)}</span> <span lang="${trl}">${esc(x.tr)}</span></div>` : ""}
      <ol class="qr-qt-q">${qs.map((q) => `<li><span lang="${lang}">${esc(q.q || "")}</span><ul>${(Array.isArray(q.options) ? q.options : []).map((o, j) =>
        (j === q.answer ? `<li class="ok"><b>${esc(o)}</b><span class="qr-sr"> (right answer)</span></li>` : `<li>${esc(o)}</li>`)).join("")}</ul></li>`).join("")}</ol>
      ${x.reply_prompt ? `<div class="qr-muted">Reply: ${esc(x.reply_prompt)}</div>` : ""}</div>`;
  }
  function qtHTML(g) {
    const t = qtOf(g), run = qtRunning(g), starting = state.qtWait && !(t && t.running);
    const rows = t && Array.isArray(t.rows) ? t.rows : [];
    const sum = t && t.summary && typeof t.summary === "object" ? Object.entries(t.summary).filter(([, s]) => s && typeof s === "object") : [];
    const samples = t && Array.isArray(t.samples) ? t.samples.filter((x) => x && typeof x === "object") : [];
    const ctl = run
      ? `<span class="qr-qt-prog" role="status">${starting ? "Starting the quality test…" : `Testing… ${qtProgress(t)}`}</span>
        <button type="button" class="qr-btn qr-sm" data-act="qt-stop" aria-disabled="${!!state.qtStop}">${state.qtStop ? "Stopping…" : "Stop"}</button>`
      : `<button type="button" class="qr-btn qr-sm" data-act="qt-run">Run quality test</button>`;
    const last = !run && t && t.total ? `<div class="qr-muted" role="status">${t.stopped ? `Stopped after ${qtProgress(t)}.` : `Done: ${qtProgress(t)}.`}</div>` : "";
    return `<div class="qr-qt"><div class="qr-gsec-h"><b>Quality test</b></div>
      <div class="qr-help">The model makes ${QT_ROUNDS} bosses and ${QT_ROUNDS} quests to show how well it does. It uses the model for a few minutes; the chat stays usable. Nothing goes into your game.</div>
      <div class="qr-row qr-wrap qr-qt-ctl">${ctl}${rows.length ? `<button type="button" class="qr-btn qr-sm" data-act="qt-copy">${icon("copy")}Copy result</button>` : ""}</div>
      ${last}${sum.map(([lang, s]) => qtTableHTML(lang, s)).join("")}
      ${samples.length ? `<details class="qr-qt-s" data-key="qt-samples" ${state.open.has("qt-samples") ? "open" : ""}><summary>Sample bosses (${samples.length})</summary>${samples.map(qtSampleHTML).join("")}</details>` : ""}</div>`;
  }
  // ---- the bench: story turns, bosses, quests and built-in corrections, kept per run so two runs compare ----
  const BENCH_VERSIONS = [["auto", "As in play"], ["v1", "Prompt v1"], ["v2", "Prompt v2"]];
  const benchOf = (g) => (g && g.bench && typeof g.bench === "object" ? g.bench : null);
  const benchRuns = (g) => { const b = benchOf(g); return b && Array.isArray(b.runs) ? b.runs.filter((r) => r && typeof r === "object" && r.id) : []; };
  const benchRunning = (g) => { const b = benchOf(g); return !!(state.benchWait || (b && b.running)); };
  const benchMetrics = (g) => { const b = benchOf(g); return b && Array.isArray(b.metrics) ? b.metrics.filter((m) => m && m.key) : []; };
  const benchCur = (g) => { const b = benchOf(g); return b && b.current ? benchRuns(g).find((r) => r.id === b.current) || null : null; };
  function benchVal(v, unit) {
    if (v == null || !Number.isFinite(Number(v))) return "–";
    const x = Number(v);
    return unit === "%" ? `${Math.round(x * 100)}%` : unit === "s" ? `${x.toFixed(1)} s` : String(Math.round(x * 100) / 100);
  }
  const benchWhen = (at) => new Date((Number(at) || 0) * 1000).toLocaleString("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  function benchName(r) {
    const v = (BENCH_VERSIONS.find(([k]) => k === r.version) || [r.version, String(r.version || "")])[1];
    return `${benchWhen(r.at)} · ${v}${r.preset ? ` · ${r.preset}` : ""}${r.running ? " (running)" : r.stopped ? " (stopped)" : ""}`;
  }
  // the two runs compared: the ones picked, else the newest (B) and the one before it (A)
  function benchPair(g) {
    const runs = benchRuns(g), ids = runs.map((r) => r.id);
    const b = ids.includes(state.benchB) ? state.benchB : ids[0] || "";
    const a = ids.includes(state.benchA) && state.benchA !== b ? state.benchA : ids.find((x) => x !== b) || "";
    return [runs.find((r) => r.id === a) || null, runs.find((r) => r.id === b) || null];
  }
  // the prompt versions a run used, per kind: first-try passes (bench by_version)
  function benchVersionsLine(r) {
    const by = r && r.by_version && typeof r.by_version === "object" ? r.by_version : {};
    const name = { boss: "bosses", quest: "quest rounds", correction: "corrections" };
    return Object.keys(by).sort().map((v) => `${v}: ${Object.entries(by[v] || {}).filter(([, x]) => x && x.runs)
      .map(([k, x]) => `${fmtN(x.first_try)} of ${fmtN(x.runs)} ${name[k] || k} first time`).join(", ")}`).join(" · ");
  }
  function benchCmpHTML(g) {
    const [a, b] = benchPair(g), ms = benchMetrics(g);
    if (!b) return "";
    const ma = (a && a.metrics) || {}, mb = b.metrics || {};
    const mark = (m) => {
      const x = ma[m.key], y = mb[m.key];
      if (!a || x == null || y == null || !Number.isFinite(Number(x)) || !Number.isFinite(Number(y))) return ["", ""];
      if (Math.abs(Number(x) - Number(y)) < 1e-9) return ["", ""];
      const bBetter = (Number(y) > Number(x)) === !!m.higher;
      return bBetter ? ["worse", "better"] : ["better", "worse"];
    };
    const cell = (v, m, word) => `<td class="${word}">${esc(benchVal(v, m.unit))}${word ? ` <span class="qr-bench-m">${word}</span>` : ""}</td>`;
    const rows = ms.map((m) => { const [wa, wb] = mark(m);
      return `<tr><th scope="row">${esc(m.label)}${m.higher ? "" : '<span class="qr-sr"> (lower is better)</span>'}</th>${a ? cell(ma[m.key], m, wa) : ""}${cell(mb[m.key], m, wb)}</tr>`; }).join("");
    const vl = benchVersionsLine(b);
    return `<table class="qr-qt-t qr-bench-t"><caption>${a ? "Run A and run B" : "The last run"}</caption>
      <thead><tr><th scope="col">Measure</th>${a ? `<th scope="col">A: ${esc(benchName(a))}</th>` : ""}<th scope="col">${a ? "B: " : ""}${esc(benchName(b))}</th></tr></thead>
      <tbody>${rows}</tbody></table>${vl ? `<div class="qr-muted qr-bench-v">Prompt versions in B: ${esc(vl)}</div>` : ""}`;
  }
  function benchHTML(g) {
    const runs = benchRuns(g), run = benchRunning(g), cur = benchCur(g), starting = state.benchWait && !cur && !state.benchProg;
    const ver = BENCH_VERSIONS.some(([k]) => k === state.benchVer) ? state.benchVer : "auto";
    const P = cur || state.benchProg, prog = P ? `${fmtN(P.done)}/${fmtN(P.total)}` : "";
    const ctl = run
      ? `<span class="qr-qt-prog" role="status">${starting ? "Starting the bench…" : `Benching… ${prog}`}</span>
        <button type="button" class="qr-btn qr-sm" data-act="bench-stop" aria-disabled="${!!state.benchStop}">${state.benchStop ? "Stopping…" : "Stop bench"}</button>`
      : `<label class="qr-bench-l">Prompts <select class="qr-bench-ver" aria-label="Prompt versions the bench uses">${BENCH_VERSIONS.map(([k, t]) => `<option value="${k}" ${k === ver ? "selected" : ""}>${t}</option>`).join("")}</select></label>
        <button type="button" class="qr-btn qr-sm" data-act="bench-run">Start bench</button>`;
    const last = runs[0], [a, b] = benchPair(g);
    const done = !run && last && last.total ? `<div class="qr-muted" role="status">${last.stopped ? `Last run stopped after ${fmtN(last.done)}/${fmtN(last.total)}.` : `Last run done: ${fmtN(last.done)}/${fmtN(last.total)}.`}</div>` : "";
    const opts = (sel) => runs.map((r) => `<option value="${esc(r.id)}" ${r.id === sel ? "selected" : ""}>${esc(benchName(r))}</option>`).join("");
    const pick = runs.length > 1 ? `<div class="qr-row qr-wrap qr-bench-pick">
        <label class="qr-bench-l">Run A <select class="qr-bench-a" aria-label="Run A to compare">${opts(a ? a.id : "")}</select></label>
        <label class="qr-bench-l">Run B <select class="qr-bench-b" aria-label="Run B to compare">${opts(b ? b.id : "")}</select></label></div>` : "";
    const copy = b ? `<button type="button" class="qr-btn qr-sm" data-act="bench-copy" data-id="${esc(b.id)}" aria-label="Copy the result of ${esc(benchName(b))} as JSON">${icon("copy")}Copy result</button>` : "";
    return `<div class="qr-qt qr-bench"><div class="qr-gsec-h"><b>Bench</b></div>
      <div class="qr-help">Measures the model and the prompt versions on fixed material: 5 story turns on a copy of this story, bosses and quest rounds, and 60 sentences with known mistakes. It uses the model for several minutes, one request at a time; the chat stays usable. Nothing goes into your game or the story.</div>
      <div class="qr-row qr-wrap qr-qt-ctl">${ctl}${copy}</div>${done}${pick}
      <div class="qr-bench-cmp">${benchCmpHTML(g)}</div></div>`;
  }
  // ---- the prompt versions (the bandit) and the tuned thresholds: Quality checks only, never in play ----
  const promptsOf = (g) => (g && g.prompts && typeof g.prompts === "object" ? g.prompts : { on: true, lines: [] });
  function promptsHTML(g) {
    const p = promptsOf(g), on = p.on !== false, lines = Array.isArray(p.lines) ? p.lines : [];
    return `<div class="qr-qt qr-bandit"><div class="qr-en-row"><span class="qr-en-l"><b>Prompt versions</b><span class="qr-muted">Bosses, quests and corrections each have two prompts. The game uses the one that passes its checks first time more often; the other still gets at least one try in ten. Counts start again when the model changes.</span></span>
      <button type="button" class="qr-switch" role="switch" aria-checked="${on}" data-act="bandit-toggle" aria-label="Try both prompt versions (off: version 1 only)">${on ? "On" : "Off"}</button></div>
      ${lines.length ? `<ul class="qr-gq-list qr-bandit-lines">${lines.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : `<div class="qr-muted">No runs with this model yet.</div>`}
      ${on ? "" : `<div class="qr-muted">Off: every request uses version 1.</div>`}</div>`;
  }
  const tuningOf = (g) => (g && g.tuning && typeof g.tuning === "object" ? g.tuning : { knobs: [], lines: [], log: [] });
  function tuningHTML(g) {
    const t = tuningOf(g), lines = Array.isArray(t.lines) ? t.lines : [], log = Array.isArray(t.log) ? t.log.filter((x) => x && x.line) : [];
    return `<div class="qr-qt qr-tuning"><div class="qr-gsec-h"><b>Tuning</b></div>
      <div class="qr-help">Two thresholds follow how you do, a small step after every five bosses or quick questions, inside fixed limits: how many everyday words a boss voicemail needs, and how many the story's German lines need.</div>
      ${lines.length ? `<ul class="qr-gq-list qr-tuning-lines">${lines.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : `<div class="qr-muted">Nothing tuned yet: every threshold is at its start.</div>`}
      ${log.length ? `<details class="qr-qt-s" data-key="tuning-log" ${state.open.has("tuning-log") ? "open" : ""}><summary>Changes (${fmtN(log.length)})</summary><ul class="qr-gq-list qr-tuning-log">${log.map((x) => `<li><span class="qr-muted">${esc(benchWhen(x.at))}</span> ${esc(x.line)}</li>`).join("")}</ul></details>` : ""}
      <div class="qr-row qr-wrap qr-qt-ctl"><button type="button" class="qr-btn qr-sm" data-act="tuning-reset" ${lines.length || log.length ? "" : 'aria-disabled="true"'}>Reset tuning</button></div></div>`;
  }
  const missesOf = (g) => (g && Array.isArray(g.misses) ? g.misses.filter((x) => x && typeof x === "object") : []);
  function questsHTML(g) {
    const Q = g.quests || {}, act = Q.active || [], done = Q.done || [];
    const rows = act.map((q) => {
      const hints = (q.hint_chunks || []).map(chunkBy).filter(Boolean);
      return `<div class="qr-gquest" data-lang="${qLangOf(q)}"><div class="qr-gquest-top">${icon("flag")}${qLangBadge(q)}<b>${esc(q.title)}</b>
          ${questClaimBtn(q)}<button type="button" class="qr-btn qr-sm" data-act="quest-skip" data-qid="${esc(q.id)}" aria-label="Skip the quest ${esc(q.title)}">Skip</button>${questBadBtn(q)}</div>
        <div class="qr-gquest-goal">${esc(q.goal)}</div>${questWhy(q)}${formNote(q)}${pickHTML(q, "p")}${exampleHTML(q, "p")}${hints.length ? `<div class="qr-quest-hints" role="group" aria-label="Phrases for this quest">${hints.map(chunkChip).join("")}</div>` : ""}</div>`;
    }).join("");
    const full = act.length >= 2, langs = gameLangs(g), enBusy = act.some((q) => q.lang === "en");
    const newBtn = (lang) => {
      const L = LANG_NAMES[lang] || "German", wait = state.questWait && (state.questLang || langs[0]) === lang;
      const busy = lang === "en" && lang !== langs[0] && enBusy;
      const why = full ? "Two quests are running. Finish or skip one first." : busy ? "An English quest is running. Finish or skip it first." : "";
      return `<button type="button" class="qr-btn qr-sm" data-act="quest-new" data-lang="${lang}" ${state.questWait || full || busy ? "disabled" : ""} ${why ? `title="${why}"` : ""}>${icon("plus")}${wait ? "Thinking of a quest…" : langs.length > 1 ? `New ${L} quest` : "New quest"}</button>`;
    };
    return `<div class="qr-gsec"><div class="qr-gsec-h" data-qhead tabindex="-1"><b>Quests</b>${done.length ? `<span class="qr-muted">${done.length} done lately</span>` : ""}</div>
      ${rows || '<div class="qr-muted">No quest right now. The story offers one every few turns, or ask for one.</div>'}
      <div class="qr-row qr-wrap">${langs.map(newBtn).join("")}</div>
      ${done.length ? `<details class="qr-gdone" data-key="g-done" ${state.open.has("g-done") ? "open" : ""}><summary>Done lately</summary>${done.map((q) =>
        `<div class="qr-gdone-row" data-qid="${esc(q.id)}">${icon("check")}<span><b>${esc(q.title)}</b>${q.why ? `<small>${esc(q.why)}</small>` : ""}${q.fix ? `<small class="qr-gdone-fix" lang="en">${esc(q.fix)}</small>` : ""}</span></div>`).join("")}</details>` : ""}</div>`;
  }
  function dailyHTML(g) {
    const info = g.daily || {}, D = state.daily;
    let body;
    if (D && D.finished) body = `<div><b>Daily five done!</b> ${D.graded} ${D.graded === 1 ? "card" : "cards"} reviewed${D.bonus ? " · +0.5 to your level" : ""}.</div>
      <div class="qr-row"><button type="button" class="qr-btn qr-sm" data-act="daily-close">Close</button></div>`;
    else if (D && D.cards[D.i]) body = `<div class="qr-help">Card ${D.i + 1} of ${D.cards.length}</div><div class="qr-daily-card">${flashHTML(D.cards[D.i], "dl-grade")}</div>
      <div class="qr-row"><button type="button" class="qr-btn qr-sm" data-act="daily-close">Stop for now</button></div>`;
    else if (info.done_today) body = `<div class="qr-muted">${icon("check")} Done today. Come back tomorrow for five more.</div>
      <div class="qr-row"><button type="button" class="qr-btn qr-sm" data-act="daily-start" ${state.dailyWait ? "disabled" : ""}>Practise again</button></div>`;
    else if (!Number(info.due)) body = '<div class="qr-muted">No cards yet. Words from the story land here as you play.</div>';
    else body = `<div>${Number(info.due)} ${Number(info.due) === 1 ? "card is" : "cards are"} ready for today.</div>
      <div class="qr-row"><button type="button" class="qr-btn qr-sm qr-primary" data-act="daily-start" ${state.dailyWait ? "disabled" : ""}>${icon("timer")}${state.dailyWait ? "Getting the cards…" : "Start"}</button></div>`;
    return `<div class="qr-gcard qr-gdaily"><div class="qr-gsec-h">${icon("repeat")}<b>Daily five</b></div>${body}</div>`;
  }
  function collHTML(g) {
    const co = state.coll, sum = g.collection || {};
    const head = `<summary>${icon("right", "qr-sum-i")}<b>Collection</b><span class="qr-muted">${fmtN(sum.total)} ${Number(sum.total) === 1 ? "word" : "words"} · ${fmtN(sum.mastered)} mastered</span></summary>`;
    let body;
    if (!co) body = '<div class="qr-muted">Loading…</div>';
    else if (co.error) body = `<div class="qr-muted">${esc(co.error)}</div>`;
    else {
      const by = co.by_rarity || {}, F = state.collF, lang = co.lang === "en" ? "en" : "de";
      const words = (co.words || []).filter((w) => F === "all" || rarityOf(w) === F);
      const chips = [["all", "All", Number(co.total) || 0], ...RARITY.map(([k, l]) => [k, l, Number(by[k]) || 0]).filter(([k, , n]) => k !== "unknown" || n)];
      const lim = state.collN;
      body = `<div class="qr-deck-kinds" role="group" aria-label="Rarity">${chips.map(([k, l, n]) => `<button type="button" class="qr-chip ${k === "all" ? "" : `r-${k}`} ${F === k ? "on" : ""}" data-act="coll-f" data-r="${k}" aria-pressed="${F === k}" aria-label="${l}: ${n}">${k === "all" ? "" : '<i class="qr-rdot" aria-hidden="true"></i>'}${l}<span class="qr-muted">${n}</span></button>`).join("")}</div>
        <div class="qr-words">${words.slice(0, lim).map((w) => `<div class="qr-word r-${rarityOf(w)}"><b lang="${lang}">${esc(w.term)}</b><small>${esc(w.translation || "")}</small>${Number(w.interval) >= 21 ? `<span class="qr-word-m" title="Mastered">${icon("check")}<span class="qr-sr">mastered</span></span>` : ""}</div>`).join("")
          || `<div class="qr-muted">${F === "all" ? "Words you meet in the story land here." : "None of these yet."}</div>`}</div>
        ${words.length > lim ? `<button type="button" class="qr-btn qr-sm" data-act="coll-more">Show all ${words.length}</button>` : ""}`;
    }
    return `<details class="qr-gcoll" data-key="g-coll" ${state.open.has("g-coll") ? "open" : ""}>${head}${body}</details>`;
  }
  function badgesHTML(g) {
    const list = g.badges || [], got = list.filter((b) => b.at).length;
    return `<details class="qr-gbadges" data-key="g-badges" ${state.open.has("g-badges") ? "open" : ""}><summary>${icon("right", "qr-sum-i")}<b>Badges</b><span class="qr-muted">${got} of ${list.length}</span></summary>
      <div class="qr-badges">${list.map((b) => `<div class="qr-bdg ${b.at ? "got" : "locked"}"><span class="qr-bdg-i">${icon(b.at ? "trophy" : "lock")}</span>
        <span class="qr-bdg-t"><b>${esc(b.title)}</b><small>${esc(b.desc || "")}</small><span class="qr-sr">${b.at ? "earned" : "not earned yet"}</span></span></div>`).join("")}</div></details>`;
  }
  const gameSwitch = (on) => `<button type="button" class="qr-switch" role="switch" aria-checked="${on}" data-act="game-toggle" aria-label="Game mode">${on ? "On" : "Off"}</button>`;
  // the English track (beside a story in another language): English XP, builder quests, Rebuild and an English boss
  const enTrackHTML = (g) => (g.lang === "en" ? "" : `<div class="qr-en-row"><span class="qr-en-l"><b>English track</b><span class="qr-muted">Your English counts too: XP, sentence quests and an English boss.</span></span>
    <button type="button" class="qr-switch" role="switch" aria-checked="${!!g.en_on}" data-act="en-toggle" aria-label="English track">${g.en_on ? "On" : "Off"}</button></div>`);
  // ---- Rebuild: a sentence of the reader's own, in pieces, to put back in order (the answer stays in the backend) ----
  const rbLang = (g) => { const ls = gameLangs(g), R = state.rb; return R && ls.includes(R.lang) ? R.lang : ls.includes("en") ? "en" : ls[0]; };
  const rbNew = (lang) => ({ lang, d: null, line: [], result: null, wait: 0, checking: 0, err: "", reveal: false });
  function rebuildHTML(g) {
    const ls = gameLangs(g), lang = rbLang(g), R = state.rb && state.rb.lang === lang ? state.rb : null, L = LANG_NAMES[lang] || "English";
    const pick = ls.length > 1 ? `<div class="qr-row qr-rb-langs" role="group" aria-label="Rebuild language">${ls.map((l) => `<button type="button" class="qr-chip ${l === lang ? "on" : ""}" data-act="rb-lang" data-lang="${l}" aria-pressed="${l === lang}">${esc(CARD_NAMES[l] || l)}</button>`).join("")}</div>` : "";
    const d = R && R.d, wait = !!(R && R.wait);
    const next = (label) => `<button type="button" class="qr-btn qr-sm${d ? "" : " qr-primary"}" data-act="rb-next" data-lang="${lang}" ${wait ? "disabled" : ""}>${d ? "" : icon("play")}${wait ? "Getting a sentence…" : label}</button>`;
    let body;
    if (!d) body = `<div class="qr-muted">${R && R.err ? esc(R.err) : `Your own ${esc(L)} sentences come back in pieces. Put them back in order.`}</div><div class="qr-row">${next("Start")}</div>`;
    else {
      const chunks = Array.isArray(d.chunks) ? d.chunks.map(String) : [], used = new Set(R.line), res = R.result, all = R.line.length === chunks.length;
      const piece = (i, k) => `<button type="button" class="qr-chip qr-rb-piece" data-act="${k == null ? "rb-put" : "rb-back"}" data-i="${k == null ? i : k}" lang="${lang}" ${res ? "disabled" : ""}
        aria-label="${k == null ? "Add" : "Take back"}: ${esc(chunks[i])}">${esc(chunks[i])}</button>`;
      const verdict = !res ? "" : res.reveal ? "" : res.right ? `<b class="qr-rb-ok">${icon("check")}Right!</b>${Number(res.xp) > 0 ? `<span class="qr-muted">+${Number(res.xp).toFixed(1)}</span>` : ""}` : "<b>Not quite.</b>";
      body = `${d.meaning ? `<div class="qr-help">Meaning: ${esc(d.meaning)}</div>` : ""}
        <div class="qr-rb-line${res && !res.reveal ? (res.right ? " ok" : " miss") : ""}" role="group" aria-label="Your sentence">${R.line.length ? R.line.map((i, k) => piece(i, k)).join("") : '<span class="qr-muted">Tap the pieces in order.</span>'}</div>
        ${res ? "" : `<div class="qr-rb-pool" role="group" aria-label="Pieces">${chunks.map((c, i) => (used.has(i) ? "" : piece(i))).join("")}</div>`}
        ${res ? `<div class="qr-rb-res" role="status">${verdict}<span>The sentence: <b lang="${lang}">${esc(res.answer || "")}</b></span></div>` : ""}
        ${R.err ? `<div class="qr-muted">${esc(R.err)}</div>` : ""}
        <div class="qr-row qr-wrap">${res ? "" : `<button type="button" class="qr-btn qr-sm qr-primary" data-act="rb-check" ${all ? "" : "disabled"} aria-busy="${!!R.checking}">${R.checking ? "Checking…" : "Check"}</button>
          <button type="button" class="qr-btn qr-sm" data-act="rb-show">Show answer</button>`}${next("Next")}</div>`;
    }
    return `<div class="qr-gcard qr-rebuild" data-lang="${lang}"><div class="qr-gsec-h">${icon("swap")}<b>Rebuild</b><span class="qr-muted">${esc(CARD_NAMES[lang] || L)}</span></div>${pick}${body}</div>`;
  }
  // ---- the reader: the quick question switch, goals and the Me view ----
  const quizOn = (g) => !!planOf(g).quiz_on;
  const quizRowHTML = (g) => (g.lang === "en" ? "" : `<div class="qr-en-row qr-quiz-row"><span class="qr-en-l"><b>Quick questions</b><span class="qr-muted">Now and then a small question about a German reply. Optional; right the first time gives a little XP.</span></span>
    <button type="button" class="qr-switch" role="switch" aria-checked="${quizOn(g)}" data-act="quiz-toggle" aria-label="Quick questions after German replies">${quizOn(g) ? "On" : "Off"}</button></div>`);
  function goalsHTML(g) {
    const p = planOf(g), opts = Array.isArray(p.goal_options) ? p.goal_options.filter((o) => o && o.id) : [];
    const mine = Array.isArray(p.goals) ? p.goals.map(String) : [];
    if (!opts.length) return "";
    return `<fieldset class="qr-goals"><legend>My goals <span class="qr-muted">(optional, up to two)</span></legend>
      <div class="qr-row qr-wrap">${opts.map((o) => { const on = mine.includes(o.id), full = !on && mine.length >= 2;
        return `<button type="button" class="qr-chip${on ? " on" : ""}" data-act="goal" data-goal="${esc(o.id)}" aria-pressed="${on}" ${full ? 'aria-disabled="true" title="Two goals at most. Unpick one first."' : ""}>${on ? icon("check") : ""}${esc(o.label || o.id)}</button>`; }).join("")}</div>
      <div class="qr-help">Quests lean towards your goals.</div></fieldset>`;
  }
  // what the reader knows, from what they did: per language its band, role, what is mastered, strengths, weaknesses
  function meLangHTML(x) {
    const list = (k, a) => (Array.isArray(a) && a.length ? `<div class="qr-me-l"><span class="qr-me-k">${k}</span><ul>${a.map((s) => `<li>${esc(s)}</li>`).join("")}</ul></div>` : "");
    const sup = x.role === "support", good = list("You're good at", x.good_at), prac = list("Worth practising", x.practise);
    return `<section class="qr-me-lang" data-lang="${esc(x.lang)}" aria-label="${esc(x.label || x.lang)}">
      <div class="qr-me-h"><b>${esc(x.label || x.lang)}</b>${x.band ? `<span class="qr-badge">${esc(x.band)}</span>${starsHTML(x.stars)}` : ""}</div>
      <div class="qr-me-role">${esc(x.role_line || "")}</div>
      ${sup ? "" : `<div class="qr-me-n">${fmtN(Number(x.words_mastered) || 0)} ${Number(x.words_mastered) === 1 ? "word" : "words"} mastered · ${fmtN(Number(x.patterns_mastered) || 0)} ${esc(x.patterns_label || "patterns")} mastered</div>
        ${good || prac ? `${good}${prac}` : '<div class="qr-muted">Play a little and this fills in.</div>'}`}</section>`;
  }
  function meHTML() {
    const m = state.me;
    const body = !m ? '<div class="qr-muted">Loading…</div>' : m.error ? `<div class="qr-muted">${esc(m.error)}</div>`
      : (Array.isArray(m.langs) ? m.langs.filter((x) => x && typeof x === "object") : []).map(meLangHTML).join("");
    return `<details class="qr-gme" data-key="g-me" ${state.open.has("g-me") ? "open" : ""}><summary>${icon("right", "qr-sum-i")}<b>Me</b><span class="qr-muted">What you know, from what you did</span></summary>
      <div class="qr-me">${body}</div></details>`;
  }
  // the Me view is asked for when it opens (and again each time), or when it shows open without data
  function wantMe(again = false) {
    if (!gameOn() || drawer.hidden || state.tab !== "learn" || state.meWait || (state.me && !again)) return;
    state.meWait = ask("me", "me");
    clearTimeout(state.meTimer);
    state.meTimer = setTimeout(() => { if (state.meWait) { state.meWait = 0; if (!state.me) { state.me = { error: "Nothing came back. Close and open it again." }; renderPlay(); } } }, 30000);
  }
  function playInner() {
    const c = get("chat"), g = state.game && state.game.chat_id === c.id ? state.game : null;
    const h = (on) => `<h4>${icon("gamepad")}Play <span class="qr-play-sw">${gameSwitch(on)}</span></h4>`;
    if (!g) return `${h(false)}<div class="qr-muted">Loading…</div>`;
    if (!g.on) return `${h(false)}<div class="qr-muted">Game mode turns the story into play: German sized to your level, quests, phrases to try, a word collection and a boss that opens each new level. No penalties.</div>`;
    return `${h(true)}${enTrackHTML(g)}${quizRowHTML(g)}${readersHTML(g)}${meHTML()}${goalsHTML(g)}${questsHTML(g)}${rebuildHTML(g)}${dailyHTML(g)}${collHTML(g)}${badgesHTML(g)}${qualityHTML(g)}`;
  }
  function playHTML() {
    const c = get("chat");
    return c.id && storyChat() ? `<section class="qr-play" aria-label="Play">${playInner()}</section>` : "";
  }
  // The control that has focus in the drawer, as a selector that finds its twin after a redraw ("" for none).
  function focusKey(n) {
    if (!n || !dbody.contains(n)) return "";
    if (n.dataset && n.dataset.act) return ["act", "id", "r", "dir", "grade", "kind", "qid", "lang", "i", "goal", "root"].filter((k) => n.dataset[k] != null)
      .map((k) => `[data-${k}="${CSS.escape(n.dataset[k])}"]`).join("");
    if (n.tagName === "SUMMARY") {
      const d = n.closest("details[data-key]");
      if (d) return `details[data-key="${CSS.escape(d.dataset.key)}"] > summary`;
      if (n.closest(".qr-daily-card")) return ".qr-daily-card summary";
    }
    return "";
  }
  // a redraw took the focused control away: its twin (or the one asked for) gets focus again
  function refocus(key, root = dbody) {
    const now = rootActive();
    if (!key || (now && now !== document.body && now.isConnected && el.contains(now))) return;
    const n = root.querySelector(key);
    if (n) n.focus({ preventScroll: true });
  }
  function keepFocus(run) { const k = focusKey(rootActive()); run(); refocus(k); }
  // the Play section again (only it, unless it should come or go); focus goes back to the control it had
  function renderPlay(focusSel) {
    if (drawer.hidden || state.tab !== "learn") return;
    const box = dbody.querySelector(".qr-play"), want = !!(get("chat").id && storyChat());
    if (!box || !want) { if (want !== !!box) keepFocus(renderDrawer); return; }
    let k = focusSel || focusKey(rootActive());
    redraw(box, playInner);
    if (QT_SWAP[k] && !box.querySelector(k)) k = QT_SWAP[k];  // the quality test started or ended under the focus
    refocus(k, box);
  }
  const QT_SWAP = { '[data-act="qt-run"]': '[data-act="qt-stop"]', '[data-act="qt-stop"]': '[data-act="qt-run"]',
    '[data-act="bench-run"]': '[data-act="bench-stop"]', '[data-act="bench-stop"]': '[data-act="bench-run"]' };
  function renderGame() { renderQuest(); renderPhrases(); renderPlay(); wantColl(); if (state.open.has("g-me")) wantMe(); }
  // ---- the daily five (the deck's review cards, five a day) ----
  function dailyStart(d) {
    const cards = Array.isArray(d.cards) ? d.cards : [];
    if (!cards.length) { state.daily = null; toast("No cards to review yet. Words from the story land here as you play."); renderPlay(); return; }
    state.daily = { cards, i: 0, graded: 0, finished: false, bonus: false };
    renderPlay('.qr-daily-card summary');
  }
  // ---- the boss: a voicemail from a character ----
  // its translation: "tr" in "tr_lang" (Indonesian for an English boss); an older boss has only "en"
  const bossTr = (d) => String(d.tr ?? d.en ?? "");
  const bossTrLang = (d) => (d.tr_lang === "id" ? "id" : "en");
  // German at A0/A1: phrase chips under the boss reply; a phrase is a full answer there
  function bossChipsHTML(lang) {
    const g = state.game;
    if (lang !== "de" || !g || !["A0", "A1"].includes(readerOf(g, "de").band)) return "";
    const chs = (Array.isArray(g.chunks) ? g.chunks : []).filter((c) => c && c.text).slice(0, 8);
    if (!chs.length) return "";
    return `<div class="qr-boss-chips"><div class="qr-help">A phrase counts as a full answer at your level.</div>
      <div class="qr-row qr-wrap" role="group" aria-label="Phrases for your reply">${chs.map((ch) => {
        const tip = [ch.en ? `EN: ${ch.en}` : "", ch.id_ ? `ID: ${ch.id_}` : ""].filter(Boolean).join(" · ");
        return `<button type="button" class="qr-phrase" data-act="boss-chip" data-text="${esc(ch.text)}" title="${esc(tip)}" aria-label="Insert ${esc(ch.text)} into your reply${tip ? ` (${esc(tip)})` : ""}"><span lang="de">${esc(ch.text)}</span></button>`; }).join("")}</div></div>`;
  }
  function bossHTML() {
    const B = state.boss, d = B.d, lang = d.lang === "en" ? "en" : "de";
    const qs = Array.isArray(d.questions) ? d.questions : [];
    if (B.result) {
      const r = B.result, sc = Math.max(0, Math.min(100, Math.round(Number(r.score) || 0))), right = Array.isArray(r.right) ? r.right : [];
      const fix = r.reply_fix && typeof r.reply_fix === "object" ? r.reply_fix : null;
      const up = r.band_after && r.band_before && r.band_after !== r.band_before;
      const disputed = Array.isArray(r.disputed) ? r.disputed.map(Number) : [];
      return `<div class="qr-boss-res">
        <div class="qr-score ${r.passed ? "ok" : ""}"><b>${sc}</b><span>/100</span></div>
        <p class="qr-boss-msg" tabindex="-1" data-focus><b>${r.passed ? "You beat the boss!" : "Good try! The boss is back tomorrow, and your bar stays full."}</b></p>
        <p class="qr-boss-band">${up ? `${icon("trophy")}<span>Level <b>${esc(r.band_before)}</b> → <b>${esc(r.band_after)}</b></span>` : `<span class="qr-muted">Your level: ${esc(r.band_after || r.band_before || "")}</span>`}</p>
        <ol class="qr-bres">${qs.map((q, i) => { const ok = !!right[i], ans = (q.options || [])[q.answer], fixed = disputed.includes(i);
          const mine = Array.isArray(B.answers) ? (q.options || [])[B.answers[i]] : undefined;
          return `<li class="${ok ? "ok" : "miss"}" data-qi="${i}">${icon(ok ? "check" : "right")}<span><span>${esc(q.q)}</span><small>${ok ? "Right" : "The answer"}: ${esc(ans ?? "")}</small>${
            fixed ? '<small>Counted as right: you said your answer is right.</small>' : !ok && mine != null ? `<small>You picked: ${esc(mine)}</small>` : ""}<span class="qr-sr">${ok ? "you got it" : "not this time"}</span>${
            !ok ? `<button type="button" class="qr-btn qr-sm qr-bdispute" data-act="boss-dispute" data-qi="${i}" ${B.disputing != null ? "disabled" : ""}
              aria-label="Question ${i + 1}: my answer is right">${B.disputing === i ? "Saving…" : "This answer is right"}</button>` : ""}</span></li>`; }).join("")}</ol>
        ${fix ? `<details class="qr-corr ${fix.ok ? "ok" : "fix"} qr-boss-fix" data-key="boss-fix"><summary>${fix.ok ? `${icon("check")}<span>Your reply looks right</span>` : `${icon("edit")}<span>See a better way to say your reply</span>`}</summary>
          <div class="qr-corr-body"><div class="qr-corr-row"><span class="qr-corr-k">You wrote</span><span lang="${lang}">${esc(fix.original || B.reply || "")}</span></div>${corrBody(fix, "boss", 0)}</div></details>` : ""}
        ${d.reply_pattern && r.reply_hit != null ? `<p class="qr-muted qr-boss-hit">${r.reply_hit ? "Your reply used the structure. Nice!" : "Next time, try the structure in your reply: it counts extra."}</p>` : ""}
        <details class="qr-boss-tr"><summary>Show the voicemail with its translation</summary><div class="qr-boss-text" lang="${lang}">${esc(d.text)}</div>${bossTr(d) ? `<div class="qr-boss-trl"><span class="qr-qt-k">${trLabel(bossTrLang(d))}</span> <span lang="${bossTrLang(d)}">${esc(bossTr(d))}</span></div>` : ""}</details>
        <div class="qr-row"><button type="button" class="qr-btn qr-sm" data-act="boss-play" aria-label="Play the voicemail again">${icon("volume")}Play again</button>
          <button type="button" class="qr-btn qr-primary" data-act="close-modal">Close</button></div></div>`;
    }
    return `<div class="qr-boss">
      <p class="qr-help"><span class="qr-badge qr-lang-b">${esc(CARD_NAMES[lang] || LANG_NAMES[lang] || lang)}</span> ${esc(d.from || "Someone")} left you a voicemail in ${esc(LANG_NAMES[lang] || "German")}. Listen (as often as you like), then answer.</p>
      <div class="qr-row qr-wrap"><button type="button" class="qr-btn qr-primary" data-act="boss-play" aria-label="Play the voicemail">${icon("volume")}Play</button>
        <button type="button" class="qr-btn qr-sm" data-act="boss-text" aria-expanded="false">Show text</button></div>
      <div class="qr-boss-text" lang="${lang}" hidden>${esc(d.text)}</div>
      ${qs.map((q, i) => `<fieldset class="qr-bq"><legend>${i + 1}. ${esc(q.q)}</legend>${(q.options || []).map((o, j) =>
        `<label class="qr-check"><input type="radio" name="qr-bq-${i}" value="${j}"> <span>${esc(o)}</span></label>`).join("")}</fieldset>`).join("")}
      <label class="qr-boss-rl">${esc(d.reply_prompt || "Answer in a few words.")}<textarea class="qr-boss-reply" rows="2" lang="${lang}" aria-label="Your reply"></textarea></label>
      ${bossChipsHTML(lang)}
      ${d.reply_example ? `<details class="qr-qex qr-boss-ex" data-key="boss-ex"><summary>Show example</summary><div class="qr-qex-t" lang="en">${esc(d.reply_example)}</div></details>` : ""}
      <div class="qr-boss-err qr-muted" role="status"></div>
      <div class="qr-row"><button type="button" class="qr-btn qr-primary" data-act="boss-submit">${icon("send")}Submit</button></div></div>`;
  }
  // the voicemail or its result in the modal; it holds input until it closes (late answers wait: modalHeld)
  function bossShow() {
    if (!state.boss) return;
    openModal(`Voicemail from ${state.boss.d.from || "a friend"}`, bossHTML());
    state.bossOpen = true;
    // the result's message, or Play (not the first answer: nothing is picked before listening)
    const f = modalBody.querySelector(state.boss.result ? "[data-focus]" : '[data-act="boss-play"]');
    if (f) f.focus({ preventScroll: true });
  }
  // the result again after a dispute; focus goes to the next "This answer is right", else to the question's row
  function bossRedraw(qi) {
    if (!state.boss || !state.bossOpen || modal.hidden) return;
    modalBody.innerHTML = bossHTML();
    const f = modalBody.querySelector('[data-act="boss-dispute"]') || modalBody.querySelector(`.qr-bres li[data-qi="${Number(qi)}"]`)
      || modalBody.querySelector("[data-focus]");
    if (f) { if (f.tagName === "LI") f.tabIndex = -1; f.focus({ preventScroll: true }); }
  }
  function bossSync() {  // the Submit button and the error line, without redrawing what was typed
    const B = state.boss, btn = modalBody.querySelector('[data-act="boss-submit"]'), err = modalBody.querySelector(".qr-boss-err");
    if (!B || !btn) return;
    btn.disabled = !!B.checking;
    btn.innerHTML = B.checking ? "Checking…" : `${icon("send")}${B.err ? "Try again" : "Submit"}`;
    if (err) err.textContent = B.err || "";
  }

  // ---------- pamor (fame) ----------
  const FAME_LEVELS = ["bintang", "terkenal", "dikenal di lingkungannya", "biasa"], TOP_FAME = ["bintang", "terkenal"];
  function topHTML(st) {
    const people = (st.cards || []).filter((x) => x.role === "character" || x.role === "persona");
    if (!people.some((x) => x.role === "character")) return "";
    const rank = (f) => { const i = FAME_LEVELS.indexOf(f); return i < 0 ? FAME_LEVELS.length : i; };
    const top = people.filter((x) => TOP_FAME.includes(x.fame)).sort((a, b) => rank(a.fame) - rank(b.fame) || a.name.localeCompare(b.name));
    const n = (f) => people.filter((x) => x.role === "character" && x.fame === f).length;
    return `<section><h4>Top characters (fame)</h4><div class="qr-help">Stars and famous characters are known to everyone even before they meet, are more active in the world, and their cards are always in the prompt when there are more than 12 characters. Changes reach the prompt after Apply now or compaction.</div>
      ${top.map((x) => `<div class="qr-linkrow"><span class="qr-badge">${esc(lab(x.fame))}</span><b>${esc(x.name)}</b>${x.role === "persona" ? '<span class="qr-muted">(your character)</span>' : ""}<span class="qr-muted">${esc(x.fame_for || "")}</span></div>`).join("") || '<div class="qr-muted">No one is a star or famous yet.</div>'}
      <div class="qr-muted">star ${n("bintang")}/5 · famous ${n("terkenal")}/10</div>
      <div class="qr-row"><button class="qr-btn qr-sm" data-act="fame-suggest">${icon("sparkles")}Suggest fame</button><button class="qr-btn qr-sm" data-act="fame-table">Set all</button></div></section>`;
  }
  // The table for every character (and the player's own card): suggestions arrive here too; nothing is saved until Save all.
  function fameModal(rows, suggested) {
    openModal(suggested ? "Fame suggestions" : "Set fame", `<div class="qr-help">${suggested ? "The model's suggestions from the card contents. Change the ones that do not fit, then Save all. " : ""}Suggested limits: star 5, famous 10.</div>
      <div class="qr-fame-count qr-muted"></div>
      ${rows.map((r) => `<div class="qr-fame-row" data-card="${Number(r.card_id)}" ${r.persona ? "data-persona" : ""}><b>${esc(r.name)}</b>${r.persona ? '<span class="qr-muted">(your character)</span>' : ""}${suggested && (r.current || "") !== (r.fame || "") ? `<span class="qr-muted">now: ${esc(lab(r.current) || "-")}</span>` : ""}
        <select class="fm-fame"><option value=""></option>${FAME_LEVELS.map((f) => `<option value="${f}" ${f === r.fame ? "selected" : ""}>${lab(f)}</option>`).join("")}</select>
        <input class="fm-for" value="${esc(r.fame_for || "")}" placeholder="Known for">${r.reason ? `<span class="qr-muted qr-fame-why">${esc(r.reason)}</span>` : ""}</div>`).join("") || "No characters yet."}
      <button class="qr-btn qr-primary" data-act="fame-save">${icon("check")}Save all</button>`);
    fameCount();
  }
  function fameCount() {
    const box = $(".qr-modal-body .qr-fame-count");
    if (!box) return;
    const vals = [...$(".qr-modal-body").querySelectorAll(".qr-fame-row:not([data-persona]) .fm-fame")].map((s) => s.value);
    const b = vals.filter((v) => v === "bintang").length, t = vals.filter((v) => v === "terkenal").length;
    box.innerHTML = `star ${b}/5 · famous ${t}/10${b > 5 || t > 10 ? ' <span class="qr-badge warn">over the limit</span>' : ""}`;
  }
  function tabStory() {
    const st = get("story"), c = get("chat"), lib = get("library");
    if (!st.id) return c.kind === "studio" ? `<p class="qr-muted">This is Studio. The cards being built are in the right panel.</p>`
      : `<p class="qr-muted">This chat is not a story.</p><button class="qr-btn qr-primary" data-act="story-wizard">${icon("book")}Start a new story</button>`;
    const roles = get("boot").roles || [];
    const cf = (c.conflicts || []).length ? `<section class="qr-conflicts"><h4>${icon("warn")}Instructions that fight the language rules</h4>
      <div class="qr-help">The model is told to follow the language rules, but these lines pull it the other way. Edit them for steadier output.</div>
      ${c.conflicts.map((x) => `<div class="qr-fact">${icon("warn")}<div><b>${esc(x.where)}</b><br>${esc(x.what)}</div></div>`).join("")}</section>` : "";
    return `${cf}<section><h4>${esc(st.title)}</h4>${st.cards.map((x) => `<div class="qr-linkrow">${x.avatar ? `<img class="qr-avatar sm" src="data:image/png;base64,${x.avatar}" alt="">` : icon("card")}
        <span class="qr-muted">${esc((get("boot").types || {})[x.role] || x.role)}</span><b>${esc(x.name)}</b>
        ${x.latest > x.version ? '<span class="qr-badge" title="Takes effect after Apply now or compaction">new version</span>' : ""}
        <button class="qr-icon qr-xs" data-act="open-card" data-id="${x.id}" title="Open">${icon("edit")}</button>
        <button class="qr-icon qr-xs" data-act="detach" data-id="${x.id}" data-role="${esc(x.role)}" title="Detach">${icon("x")}</button></div>`).join("")}
      <div class="qr-row"><select class="qr-attach-role">${roles.map((r) => `<option value="${r}">${esc((get("boot").types || {})[r] || r)}</option>`).join("")}</select>
        <select class="qr-attach-card"><option value="">Attach a card…</option>${(lib.cards || []).map((x) => `<option value="${x.id}">${esc(x.type)} · ${esc(x.name)}</option>`).join("")}</select>
        <button class="qr-btn qr-sm" data-act="attach-card">Attach</button></div></section>
      ${topHTML(st)}
      <section><h4>Story book</h4>${Object.entries(st.canon || {}).map(([k, v]) => `<div class="qr-canon" data-sec="${esc(k)}"><b>${esc(k)}</b><textarea rows="3">${esc(v)}</textarea>
        <button class="qr-btn qr-sm" data-act="canon-save">Save</button></div>`).join("")}
        <div class="qr-canon" data-sec=""><input class="qr-canon-new" placeholder="New section, e.g. Open plot lines"><textarea rows="2"></textarea><button class="qr-btn qr-sm" data-act="canon-save">${icon("plus")}Add</button></div></section>
      <section><h4>Story board</h4><div class="qr-help">What the checkers noticed and the next turns will fix, and the record they check against. Correct anything wrong here (or type /koreksi in the chat): the next turns follow it.</div>
        <div class="qr-board">${boardHTML()}</div></section>
      <section><h4>Story threads</h4><div class="qr-threads">${threadsHTML()}</div></section>
      <section><h4>Card change proposals</h4><div class="qr-help">The model proposes changes to character cards as the story develops (automatically after compaction). You decide.</div>
        <div class="qr-props">${propsHTML()}</div><button class="qr-btn qr-sm" data-act="props-make">${icon("sparkles")}Ask for proposals now</button></section>
      <section><h4>Character memory</h4><div class="qr-help">What each character knows or believes in this chat (active branch). Characters act only on this.</div>
        <div class="qr-know">${knowHTML()}</div></section>
      <section><h4>Consistency bench</h4><div class="qr-help">Plays a long run of real turns in a test chat of this story: plants five facts (a pet, an item, an injury, a promise, a secret), asks about them later, and counts what the story kept, leaked or contradicted. Takes the model like normal turns (on the GPU about 30-60 s a turn); Stop ends it.</div>
        <div class="qr-consist">${consistHTML()}</div></section>
      <section><h4>Never forget</h4><textarea class="qr-nf" rows="4" placeholder="One fact per line">${esc((st.never_forget || []).join("\n"))}</textarea>
        <button class="qr-btn qr-sm" data-act="nf-save">Save</button></section>
      ${(st.pending || []).length ? `<section><h4>Waiting for the next epoch</h4>${st.pending.map((p) => `<div class="qr-muted">• ${esc(p)}</div>`).join("")}
        <button class="qr-btn qr-sm" data-act="apply-now">${icon("refresh")}Apply now</button></section>` : ""}`;
  }
  function tabCards() {
    const lib = get("library"), types = get("boot").types || {};
    const card = state.cards.get(state.cardView) || {};
    if (state.cardView && card.id === state.cardView) {
      return `<button class="qr-btn qr-sm" data-act="cards-back">${icon("left")}Library</button>${cardForm(card, false)}`;
    }
    const q = state.libFilter.toLowerCase();
    const by = {};
    for (const c of lib.cards || []) if (!q || c.name.toLowerCase().includes(q)) (by[c.type] ||= []).push(c);
    return `<div class="qr-row qr-wrap"><input class="qr-lib-filter" placeholder="Search cards" value="${esc(state.libFilter)}">
        <button class="qr-btn qr-sm" data-act="card-import">${icon("upload")}Import (qcard / SillyTavern JSON/PNG)</button>
        <button class="qr-btn qr-sm" data-act="story-wizard">${icon("book")}Start a story</button></div>
      ${Object.keys(types).map((t) => `<section><h4>${esc(types[t])} <button class="qr-btn qr-sm" data-act="card-new" data-type="${t}">${icon("plus")}New</button>
        <button class="qr-btn qr-sm" data-act="schema" data-type="${t}">Schema</button></h4>
        ${(by[t] || []).map((c) => `<button class="qr-libitem" data-act="open-card" data-id="${c.id}">${icon("card")}<span>${esc(c.name)}</span><span class="qr-muted">v${c.version}</span></button>`).join("") || '<div class="qr-muted">None yet.</div>'}</section>`).join("")}`;
  }
  function tabMemory() {
    const a = state.memory || { rows: [], log: [] };
    return `<label class="qr-search">${icon("search")}<input class="qr-mem-q" placeholder="Search memory" value="${esc(a.q || "")}"></label>
      <section><h4>Memory</h4>${(a.rows || []).map((m) => `<div class="qr-memrow"><span class="qr-badge">${esc(m.scope)}${m.kind === "summary_core" ? " · summary" : ""}</span>${m.other_branch ? '<span class="qr-badge" title="Made on another branch or chat; not used in this chat">other branch</span>' : ""}${m.forgotten_here ? '<span class="qr-badge" title="Forgotten on this branch; other branches still use it">forgotten here</span>' : ""}
        <span class="${m.other_branch ? "qr-muted" : ""}">#${m.id} ${esc(m.text)}</span><button class="qr-icon qr-xs" data-act="mem-del" data-id="${m.id}" title="Delete">${icon("trash")}</button></div>`).join("") || '<div class="qr-muted">Empty.</div>'}</section>
      <section><h4>Changes made by the model</h4>${(a.log || []).map((l) => `<div class="qr-memrow ${l.undone ? "undone" : ""}"><span class="qr-badge">${esc(l.action)}</span>
        <span>#${l.memory_id} ${esc((l.after || l.before || "").slice(0, 160))}</span>${l.undone ? '<span class="qr-muted">undone</span>' : `<button class="qr-btn qr-sm" data-act="mem-undo" data-id="${l.id}">Undo</button>`}</div>`).join("") || '<div class="qr-muted">None yet.</div>'}</section>`;
  }
  // ---- the Debug tab: the trace of the model requests (what each was for, time, tokens, what the checks caught) ----
  const LANE_NAMES = { 0: "story", 1: "asked", 5: "background" };
  const KIND_NAMES = { story: "Story reply", chat: "Chat reply", state: "State check", choices: "Choices", fact: "Fact check",
    continuity: "Continuity check", guard: "Character guard", sources: "Source check", player_fix: "Player correction", gm_brief: "GM plan", speaker: "Next speaker", quest: "Quest", judge: "Quest judge", claim: "Quest check",
    boss: "Boss", rarity: "Word rarity", correction: "Correction", translate: "Translation", word_order: "Word order",
    study: "Study", help_write: "Writing help", switch: "Sentence work", meanings: "Meanings", challenge: "Challenge", quiz: "Quick question",
    tune: "Tuning", other: "Other" };
  const kindName = (k) => KIND_NAMES[k] || String(k || "other").replace(/_/g, " ");
  const secs = (ms) => `${((Number(ms) || 0) / 1000).toFixed(1)} s`;
  const clock = (at) => new Date((Number(at) || 0) * 1000).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  function askTrace() { state.traceWait = true; ask("trace", "trace", { kind: state.traceKind || null }); }
  function traceReqHTML(r) {
    if (r.kind === "tune") return `<li>${esc(["Tuning", ...(Array.isArray(r.reasons) ? r.reasons : [])].join(" · "))}</li>`;
    const bits = [kindName(r.kind) + (r.by ? ` (${r.by})` : ""), `${LANE_NAMES[r.lane] ?? `lane ${r.lane ?? "?"}`} lane` + (r.slot != null ? ` · slot ${r.slot}` : ""), secs(r.ms)];
    if (r.prompt_tokens != null || r.output_tokens != null) bits.push(`${fmtN(r.prompt_tokens)} in, ${fmtN(r.output_tokens)} out`);
    if ((Number(r.try) || 1) > 1) bits.push(`try ${r.try}`);
    if (r.test) bits.push(r.test === "bench" ? "bench" : "quality test");
    if (r.pv) bits.push(`prompt ${r.pv}`);
    const gates = Array.isArray(r.gates) ? r.gates : [], checked = Array.isArray(r.checked) ? r.checked : [];
    const caught = gates.length ? ` · <span class="qr-tr-caught">caught: ${esc(gates.join(", "))}</span>` : checked.length ? " · checked, nothing caught" : "";
    return `<li class="${r.ok === false ? "bad" : ""}">${esc(bits.join(" · "))}${caught}${r.fallback ? " · <b>fallback</b>" : ""}${r.error ? ` · <span class="qr-error">${esc(r.error)}</span>` : ""}</li>`;
  }
  // the kind filter's options (every kind recorded, and the one chosen even before the trace came)
  function traceKindOpts() {
    const t = state.trace, kinds = [...(t && Array.isArray(t.kinds) ? t.kinds : [])];
    if (state.traceKind && !kinds.includes(state.traceKind)) kinds.push(state.traceKind);
    return `<option value="">All</option>${kinds.map((k) => `<option value="${esc(k)}" ${k === state.traceKind ? "selected" : ""}>${esc(kindName(k))}</option>`).join("")}`;
  }
  function tabDebug() {
    return `<section class="qr-trace"><h4>Trace</h4>
      <div class="qr-help">Every model request: what it was for, how long it took, its tokens, and what the checks caught. Never the text. It stays on this computer.</div>
      <div class="qr-row qr-wrap qr-tr-bar"><label class="qr-tr-kind">Kind <select class="qr-trace-kind">${traceKindOpts()}</select></label><button type="button" class="qr-btn qr-sm" data-act="trace-refresh">Refresh</button><button type="button" class="qr-btn qr-sm" data-act="trace-copy">Copy</button></div>
      <div class="qr-tr-body">${traceBody()}</div></section>
      <section class="qr-sigs">${signalsHTML()}</section>`;
  }
  // the learning signals: how many are kept, per kind, and Copy (JSON lines; shown to select when copying fails)
  const SIG_NAMES = { hover: "look-ups", listen: "listens", relisten: "listens again", shadow: "shadowing", answer_ms: "answer times",
    quest_skip: "quests skipped", quest_giveup: "quests given up", quest_bad: "bad quests", too_hard: "too hard", too_easy: "too easy",
    claim: "I did use it", quest_done: "quests done", correction: "corrections", rebuild: "rebuilds", card: "card grades",
    boss_answer: "boss answers", boss_reply: "boss replies" };
  function signalsHTML() {
    const s = state.trace && !state.trace.error && state.trace.signals && typeof state.trace.signals === "object" ? state.trace.signals : null;
    const kinds = s && s.kinds && typeof s.kinds === "object" ? Object.entries(s.kinds) : [];
    const count = !s ? "" : s.total ? `${fmtN(s.total)} kept: ${kinds.map(([k, n]) => `${esc(SIG_NAMES[k] || String(k).replace(/_/g, " "))} ${fmtN(n)}`).join(", ")}.` : "None yet.";
    return `<h4>Learning signals</h4>
      <div class="qr-help">What you look up, listen to and get right, word by word, so the game can learn what you know. Only words and scores, never your messages. It stays on this computer.</div>
      ${count ? `<p class="qr-sig-n">${count}</p>` : ""}
      <div class="qr-row qr-wrap"><button type="button" class="qr-btn qr-sm" data-act="signals-copy" aria-busy="${!!state.sigWait}">${state.sigWait ? "Getting the signals…" : "Copy signals"}</button></div>
      ${state.sigText ? `<label class="qr-sig-text">Could not copy here. Select the lines and press Ctrl+C.<textarea readonly rows="6">${esc(state.sigText)}</textarea></label>` : ""}`;
  }
  function renderSignals() {
    if (drawer.hidden || state.tab !== "debug") return;
    const box = dbody.querySelector(".qr-sigs");
    if (!box) return;
    const k = focusKey(rootActive());
    redraw(box, signalsHTML);
    refocus(k, box);
  }
  // a new trace: only the part under the bar is drawn again (the filter and the buttons keep focus), the open turns stay
  function renderTrace() {
    if (drawer.hidden || state.tab !== "debug") return;
    const body = dbody.querySelector(".qr-tr-body"), sel = dbody.querySelector(".qr-trace-kind");
    if (!body || !sel) { keepFocus(renderDrawer); return; }
    const k = focusKey(rootActive());
    redraw(body, traceBody);
    renderSignals();
    const opts = traceKindOpts();
    if (sel._opts !== opts) { sel.innerHTML = opts; sel._opts = opts; }
    sel.value = state.traceKind || "";
    refocus(k, body);
  }
  function traceBody() {
    const t = state.trace, wait = state.traceWait ? `<p class="qr-muted">Loading…</p>` : "";
    if (!t || (wait && (t.kind || "") !== (state.traceKind || ""))) return wait || `<p class="qr-muted">Nothing yet.</p>`;  // another kind is on its way
    if (t.error) return `<p class="qr-error">${esc(t.error)}</p>`;
    const sum = Object.entries(t.summary && typeof t.summary === "object" ? t.summary : {});
    const sumHTML = sum.length ? `<p><b>Per kind</b></p><ul class="qr-tr-sum">${sum.map(([k, s]) => `<li><b>${esc(kindName(k))}</b>: ${fmtN(s.runs)} ${s.runs === 1 ? "run" : "runs"}`
      + (s.pass_rate != null ? `, ${Math.round(s.pass_rate * 100)}% passed first time` : "") + (s.avg_ms != null ? `, ${secs(s.avg_ms)} on average` : "")
      + (s.avg_output != null ? `, ${fmtN(s.avg_output)} tokens out` : "") + (s.fallbacks ? `, ${fmtN(s.fallbacks)} ${s.fallbacks === 1 ? "fallback" : "fallbacks"}` : "")
      + (s.errors ? `, ${fmtN(s.errors)} ${s.errors === 1 ? "error" : "errors"}` : "") + "</li>").join("")}</ul>` : "";
    const turns = Array.isArray(t.turns) ? t.turns : [];
    const turnHTML = (g) => {
      const k = `tr-${g.turn}`, rs = Array.isArray(g.requests) ? g.requests : [];
      const ms = rs.reduce((a, r) => a + (Number(r.ms) || 0), 0), tries = Math.max(1, ...rs.map((r) => Number(r.try) || 1));
      const caught = rs.some((r) => Array.isArray(r.gates) && r.gates.length);
      const checks = Array.isArray(g.checks) ? g.checks : [], notes = Array.isArray(g.notes) ? g.notes : [];
      const high = notes.filter((n) => n.severity === "high").length;
      const notesHTML = notes.length ? `<li><b>Blackboard</b> (${fmtN(notes.length)} ${notes.length === 1 ? "note" : "notes"})<ul>${notes.map((n) => `<li class="${n.severity === "high" ? "bad" : ""}">${esc(`[${n.severity}] ${n.agent} · ${n.kind}${n.who ? ` · ${n.who}` : ""}: ${n.text}${n.fix ? ` → ${n.fix}` : ""}${n.status !== "open" ? ` (${n.status})` : ""}`)}</li>`).join("")}</ul></li>` : "";
      return `<details class="qr-tr-turn" data-key="${esc(k)}" ${state.open.has(k) ? "open" : ""}><summary>${icon("right", "qr-sum-i")}<span>${esc(clock(g.at))} · ${fmtN(rs.length)} ${rs.length === 1 ? "request" : "requests"} · ${secs(ms)}${tries > 1 ? ` · ${tries} tries` : ""}${caught ? " · caught" : ""}${checks.length ? ` · ${fmtN(checks.length)} later ${checks.length === 1 ? "check" : "checks"}` : ""}${notes.length ? ` · ${fmtN(notes.length)} ${notes.length === 1 ? "note" : "notes"}${high ? ` (${high} severe)` : ""}` : ""}${g.revised ? " · revised" : ""}</span></summary>
        <ul class="qr-tr-reqs">${rs.map(traceReqHTML).join("")}${checks.map(traceReqHTML).join("")}${notesHTML}</ul></details>`;
    };
    const other = Array.isArray(t.other) ? t.other : [];
    return `${sumHTML}<p><b>Last turns</b> <span class="qr-muted">(newest first)</span></p>${turns.length ? turns.map(turnHTML).join("") : `<p class="qr-muted">No turns yet.</p>`}
      ${other.length ? `<details class="qr-tr-turn" data-key="tr-other" ${state.open.has("tr-other") ? "open" : ""}><summary>${icon("right", "qr-sum-i")}<span>Other requests, outside a turn (${fmtN(other.length)})</span></summary>
        <ul class="qr-tr-reqs">${other.map(traceReqHTML).join("")}</ul></details>` : ""}`;
  }
  function tabModel() {
    const boot = get("boot"), s = get("server");
    const sel = state.modelSel || s.preset || (boot.presets[0] || {}).name;
    const p = boot.presets.find((x) => x.name === sel) || boot.presets[0];
    const ctxs = Object.entries(boot.ctx_choices || {}).filter(([, v]) => v <= p.yarn_max);
    return `<section><h4>Server</h4><div class="qr-srv"><i class="qr-dot ${s.phase === "ready" ? "ok" : s.phase === "failed" ? "bad" : s.phase === "idle" ? "off" : "wait"}"></i>
        <b>${esc(s.preset || "None")}</b> <span class="qr-muted">${esc(s.phase || "")}${s.ctx ? ` · ${fmtN(s.ctx)} token` : ""}${s.mtp ? " · MTP" : ""}${s.embed ? ` · embedder ${s.embed_ready ? "ready" : "loading"}${s.rerank_state && s.rerank_state !== "off" ? ` · reranker ${s.rerank_state}` : ""}` : ""}</span></div>
      ${(s.warnings || []).map((w) => `<div class="qr-flag">${icon("warn")}${esc(w)}</div>`).join("")}${s.error ? `<pre class="qr-error">${esc(s.error)}</pre>` : ""}
      <div class="qr-muted qr-gpu">${s.gpu ? `GPU ${s.gpu.util.toFixed(0)}% · VRAM ${s.gpu.used_gb.toFixed(1)} / ${s.gpu.total_gb.toFixed(0)} GB` : ""}</div>
      ${s.installed ? "" : `<div class="qr-flag">${icon("warn")}Not installed. Click Install in the model server cell.</div>`}</section>
      <section><h4>Switch model</h4><label>Model<select class="qr-model-sel">${boot.presets.map((x) => `<option ${x.name === sel ? "selected" : ""}>${esc(x.name)}</option>`).join("")}</select></label>
      <label>Context<select class="qr-ctx-sel">${ctxs.map(([k, v]) => `<option value="${v}" ${v === (state.modelCtx || s.ctx || (p.max_ctx >= 409600 ? 409600 : p.max_ctx)) ? "selected" : ""}>${esc(k)}</option>`).join("")}</select></label>
      ${p.yarn_exp ? '<div class="qr-help">Above 262K this uses YaRN without an official recipe for this model (experimental).</div>' : ""}
      <label class="qr-check"><input type="checkbox" class="qr-mtp" ${state.modelMtp === false ? "" : "checked"}> MTP</label><label class="qr-check"><input type="checkbox" class="qr-emb" ${state.modelEmb === false ? "" : "checked"}> Embedder</label>
      <select class="qr-emb-model">${["0.6B", "4B"].map((m) => `<option ${m === (state.modelEmbModel || s.embed_model || s.embed_default || "4B") ? "selected" : ""}>${m}</option>`).join("")}</select>
      <div class="qr-help">Switching models reprocesses the whole context on the next turn (several minutes for a long chat).</div>
      <div class="qr-row"><button class="qr-btn qr-primary" data-act="model-start">${icon("cpu")}Start</button><button class="qr-btn qr-danger" data-act="model-stop">Stop</button></div></section>`;
  }
  function tabLearn() {
    const v = state.vocab || { due: [], all: [] }, c = get("chat"), K = state.deckKind;
    const vdue = v.due || [], vall = v.all || [];
    const pick = (arr) => (K === "all" ? arr : arr.filter((x) => kindOf(x) === K));
    const due = pick(vdue), all = pick(vall), card = due[0];
    const dueN = (k) => (k === "all" ? vdue.length : vdue.filter((x) => kindOf(x) === k).length);
    const kinds = [["all", "All"], ["word", "Words"], ["sentence", "Sentences"], ["mistake", "Mistakes"]];
    const practice = c.id && storyChat() ? `<section><h4>Practice</h4>
        <div class="qr-row qr-wrap"><button class="qr-btn qr-primary" data-act="session">${icon("timer")}5-minute session</button>
          <button class="qr-btn" data-act="ch-start" data-lang="de">${icon("target")}Challenge: German</button>
          <button class="qr-btn" data-act="ch-start" data-lang="en">${icon("target")}Challenge: English</button></div>${chHTML()}</section>`
      : '<section><h4>Practice</h4><p class="qr-muted">Open a story chat for the 5-minute session and the challenges.</p></section>';
    const empty = { mistake: "Mistakes you save from corrections land here.", sentence: "Save sentences from the line card: point at or tap a German line.",
      word: "New German words from the story land here.", all: "New German words from the story land here; save sentences and mistakes as you play." }[K];
    return `${playHTML()}${practice}
      <section><h4>Flashcards (${due.length} due)</h4>
        <div class="qr-deck-kinds" role="group" aria-label="Deck">${kinds.map(([k, l]) => `<button class="qr-chip ${K === k ? "on" : ""}" data-act="deck-kind" data-kind="${k}" aria-pressed="${K === k}" aria-label="${l}: ${dueN(k)} due">${l}<span class="qr-muted">${dueN(k)}</span></button>`).join("")}</div>
        ${card ? flashHTML(card) : `<div class="qr-muted">Nothing due${K === "all" ? "" : " in this deck"}.</div>`}</section>
      <section><h4>Skills</h4>${skillsHTML()}</section>
      <section><h4>Deck (${all.length})</h4>${all.map((x) => `<div class="qr-deckrow">${K === "all" ? `<span class="qr-badge">${kindOf(x)}</span>` : ""}
        <div class="qr-deck-txt"><b lang="${esc(x.lang || "de")}">${esc(x.term)}</b><span class="qr-muted">${esc(x.translation)}</span></div>
        <button class="qr-icon qr-xs" data-act="vocab-del" data-id="${x.id}" title="Delete" aria-label="Delete ${esc(x.term)}">${icon("trash")}</button></div>`).join("") || `<div class="qr-muted">${empty}</div>`}</section>
      ${c.id ? learnSettingsHTML(sets()) : ""}`;
  }

  // ---------- story wizard ----------
  function storyWizard() {
    send("library");
    state.wizard = true;
    renderWizard();
  }
  function renderWizard() {
    if (!state.wizard) return;
    // keep what the user already picked when the card list changes underneath
    const body = $(".qr-modal-body"), prev = body.querySelector(".qr-wizard") ? {
      title: body.querySelector(".wz-title")?.value || "", greet: body.querySelector(".wz-greet")?.value || "1",
      roles: Object.fromEntries([...body.querySelectorAll("select[data-role]")].map((x) => [x.dataset.role, x.value])),
      chars: new Set([...body.querySelectorAll(".qr-wz-chars input:checked")].map((x) => x.value)) } : null;
    const lib = get("library"), types = get("boot").types || {};
    const opt = (t) => (lib.cards || []).filter((c) => c.type === t).map((c) => `<option value="${c.id}">${esc(c.name)}</option>`).join("");
    openModal("Start a story", `<div class="qr-wizard">
      <label>Title<input class="wz-title" placeholder="Empty = from the scenario"></label>
      ${["world", "scenario", "persona", "style", "gm"].map((t) => `<label>${esc(types[t] || t)}<select data-role="${t}"><option value="">${t === "style" || t === "gm" ? "default" : "none"}</option>${opt(t)}</select></label>`).join("")}
      <div class="qr-flabel">Characters</div><div class="qr-wz-chars">${(lib.cards || []).filter((c) => c.type === "character").map((c) => `<label class="qr-check"><input type="checkbox" value="${c.id}"> ${esc(c.name)}</label>`).join("") || '<span class="qr-muted">No character cards yet. Make one in Studio or import one.</span>'}</div>
      <label>Opening message #<input class="wz-greet" type="number" min="1" value="1"></label>
      <div class="qr-row"><button class="qr-btn qr-primary" data-act="wizard-go">${icon("book")}Start</button><button class="qr-btn" data-act="studio">${icon("sparkles")}Build in Studio first</button></div></div>`, { wizard: true });
    if (prev) {
      body.querySelector(".wz-title").value = prev.title;
      body.querySelector(".wz-greet").value = prev.greet;
      for (const x of body.querySelectorAll("select[data-role]")) if (prev.roles[x.dataset.role] !== undefined) x.value = prev.roles[x.dataset.role];
      for (const x of body.querySelectorAll(".qr-wz-chars input")) x.checked = prev.chars.has(x.value);
    }
  }

  // ---------- events ----------
  function addFiles(files) {
    for (const f of files) {
      if (f.size > MAX_FILE) { toast(`${f.name} is larger than 25 MB.`, "warn"); continue; }
      if ((f.type || "").startsWith("audio/")) { toast(`${f.name}: audio is not supported.`, "warn"); continue; }
      state.pending.push(f);
    }
    renderPending();
  }
  function renderPending() {
    const box = $(".qr-pending");
    box.hidden = !state.pending.length;
    box.innerHTML = state.pending.map((f, i) => `<span class="qr-att">${icon("clip")}${esc(f.name)} <span class="qr-muted">${kb(f.size)}</span><button class="qr-icon qr-xs" data-act="unpend" data-i="${i}">${icon("x")}</button></span>`).join("");
  }
  const LONG_PH = input.placeholder;
  const ro2 = new ResizeObserver(() => { input.placeholder = el.clientWidth < 640 ? "Send a message" : LONG_PH; });
  ro2.observe(el);
  listen("keydown", (e) => {
    if (e.key !== "Escape" || e.isComposing || e.keyCode === 229) return;  // Escape that cancels IME input is not ours
    if (!modal.hidden) askCloseModal();
    else if (state.lc) closeCard(true);
    else if (state.hw) { state.hw = null; renderHw(); input.focus(); }
  });
  // Tab and Shift+Tab stay inside an open modal
  listen("keydown", (e) => {
    if (e.key !== "Tab" || modal.hidden) return;
    const f = [...modalBox.querySelectorAll(FOCUSABLE)].filter((n) => !n.closest("[hidden]") && n.getClientRects().length);
    if (!f.length) return;
    const i = f.indexOf(rootActive());
    if (i < 0 || (e.shiftKey && i === 0) || (!e.shiftKey && i === f.length - 1)) { e.preventDefault(); (e.shiftKey ? f[f.length - 1] : f[0]).focus(); }
  });
  // German lines: Enter or Space opens the line card; a cloze gap checks on Enter; a hard word shows its meaning
  listen("keydown", (e) => {
    const t = e.target;
    if (!t.classList) return;
    if (t.classList.contains("cz")) { if (e.key === "Enter") { e.preventDefault(); checkCloze(t); } return; }
    if ((e.key === "Enter" || e.key === " ") && t.classList.contains("qq") && inChat(t)) { e.preventDefault(); lineClick(t, true); return; }
    if ((e.key === "Enter" || e.key === " ") && t.classList.contains("qr-hard")) { e.preventDefault(); tipFix(t); t.classList.toggle("on"); if (t.classList.contains("on")) hoverSig(t); }
  });
  listen("input", (e) => { const t = e.target; if (t.classList && t.classList.contains("cz")) state.cloze.set(t.dataset.k, { v: t.value }); });
  listen("focusin", (e) => { const t = e.target; if (t.matches && t.matches(".qq[data-tr], .qr-hard")) tipFix(t); });
  // the line card opens after a short pause on a German line (mouse and pen; touch opens it with a tap) and closes
  // shortly after the pointer leaves both the line and the card, unless it was pinned by a click
  const hoverPtr = (e) => !e.pointerType || e.pointerType === "mouse" || e.pointerType === "pen";
  listen("pointerover", (e) => {
    if (!hoverPtr(e) || !e.target.closest) return;
    const t = e.target, tip = t.closest(".qq[data-tr], .qr-hard");
    if (tip) tipFix(tip);
    if (t.closest(".qr-lc")) { clearTimeout(lcTimer); return; }
    const q = t.closest(".qq");
    if (!q || !cardOn() || !inChat(q) || t.closest("input.cz")) return;
    if (state.lc && state.lc.q === q) { clearTimeout(lcTimer); return; }
    if ((state.lc && state.lc.pinned) || lfBlocked(q)) return;
    clearTimeout(lcTimer);
    lcTimer = setTimeout(() => { if (q.isConnected) openCard(q, false); }, 280);
  });
  // a signal when the pointer rests on a hard word or a German line (moving inside it does not start again)
  listen("pointerover", (e) => {
    if (!hoverPtr(e) || !e.target.closest) return;
    const tip = e.target.closest(".qq, .qr-hard");
    if (tip === sig.tip) return;
    clearTimeout(sig.hover);
    sig.tip = tip;
    if (tip) sig.hover = setTimeout(() => { if (sig.tip === tip) hoverSig(tip); }, 500);
  });
  listen("pointerleave", () => { clearTimeout(sig.hover); sig.tip = null; });
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") sigFlush(true); }, { signal: ac.signal });
  window.addEventListener("pagehide", () => sigFlush(true), { signal: ac.signal });
  listen("pointerout", (e) => {
    if (!hoverPtr(e) || !e.target.closest) return;
    const from = e.target.closest(".qq, .qr-lc");
    if (!from) return;
    const to = e.relatedTarget;
    if (to && to.closest && (from.contains(to) || to.closest(".qr-lc") || (state.lc && to.closest(".qq") === state.lc.q))) return;
    clearTimeout(lcTimer);
    if (state.lc && !state.lc.pinned) lcTimer = setTimeout(() => { if (state.lc && !state.lc.pinned) closeCard(); }, 300);
  });
  const grow = () => { input.style.height = "auto"; input.style.height = `${Math.min(input.scrollHeight, 240)}px`; };
  input.addEventListener("input", grow);
  // Drafts, per chat: kept as they are typed (in memory, and in this browser's storage when there is some), put back
  // when the chat opens again or the page reloads.
  const drafts = new Map();
  let draftTimer = 0;
  function saveDraft(cid, text) {
    if (!cid) return;
    const t = String(text || "");
    drafts.set(String(cid), t);
    if (t.trim()) sset("localStorage", `qr-draft:${cid}`, t); else sdel("localStorage", `qr-draft:${cid}`);
  }
  const loadDraft = (cid) => (!cid ? "" : drafts.has(String(cid)) ? drafts.get(String(cid)) : sget("localStorage", `qr-draft:${cid}`) || "");
  input.addEventListener("input", () => {
    const cid = get("chat").id, t = input.value;
    if (!cid) return;
    if (!t.trim()) state.ins.delete(String(cid));  // an emptied draft has nothing inserted left
    drafts.set(String(cid), t);
    clearTimeout(draftTimer);
    draftTimer = setTimeout(() => saveDraft(cid, t), 400);
  });
  input.addEventListener("keydown", (e) => {
    if (e.key !== "Enter" || e.shiftKey || e.isComposing || e.keyCode === 229) return;  // 229: Enter that ends IME input
    e.preventDefault();
    if (!input.value.trim() && !state.pending.length) return;  // an empty Enter never stops a reply (Stop is the button)
    $(".qr-form").requestSubmit();
  });
  input.addEventListener("paste", (e) => { const fs = [...(e.clipboardData?.files || [])]; if (fs.length) { e.preventDefault(); addFiles(fs); } });
  $(".qr-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = input.value.trim();
    // While a reply is written the round button is Stop, draft or not; Enter queues the draft.
    if (model.get("busy") && ((e.submitter && e.submitter.classList.contains("qr-send")) || (!text && !state.pending.length))) { send("stop"); return; }
    if (!text && !state.pending.length) return;
    if (state.sending) return;
    // clear first: a second Enter while big files are read must not send the same message twice
    const pending = state.pending;
    if (state.hw && !state.hw.loading) { state.hw = null; renderHw(); }
    if (state.rec && state.rec.purpose === "dictate") stopRec(true);
    dropDictation();
    const cid = get("chat").id;
    // text put in from phrase chips or the writing help (still in the message) does not count as the reader's own
    const insAll = state.ins.get(String(cid)) || [], inserted = insAll.filter((x) => text.includes(x));
    state.ins.delete(String(cid));
    state.sending = true; input.value = ""; state.pending = []; renderPending(); grow();
    clearTimeout(draftTimer); saveDraft(cid, "");
    try {
      const files = await Promise.all(pending.map(async (f) => ({ name: f.name, mime: f.type || "", b64: await readB64(f) })));
      send("send", inserted.length ? { text, files, inserted } : { text, files });
      fol.jump();
    } catch (err) {
      input.value = text; state.pending = pending; renderPending(); grow(); saveDraft(cid, text); state.ins.set(String(cid), insAll);
      toast(`Could not read the attachment: ${err}`, "error");
    } finally { state.sending = false; }
  });
  const main = $(".qr-main");
  let depth = 0;
  main.addEventListener("dragenter", (e) => { if (e.dataTransfer?.types?.includes("Files")) { depth++; $(".qr-drop").hidden = false; } });
  main.addEventListener("dragleave", () => { depth = Math.max(0, depth - 1); if (!depth) $(".qr-drop").hidden = true; });
  main.addEventListener("dragover", (e) => e.preventDefault());
  main.addEventListener("drop", (e) => { e.preventDefault(); depth = 0; $(".qr-drop").hidden = true; addFiles([...(e.dataTransfer?.files || [])]); });
  $(".qr-search-in").addEventListener("input", renderChats);
  $(".qr-search-in").addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.value.trim()) send("search", { q: e.target.value.trim() }); });
  listen("toggle", (e) => {
    const d = e.target;
    if (!(d instanceof HTMLDetailsElement) || !d.dataset.key) return;
    const was = state.open.has(d.dataset.key);  // a redraw makes an open one again: not opened by the reader
    d.open ? state.open.add(d.dataset.key) : state.open.delete(d.dataset.key);
    if (d.dataset.key === "g-coll" && d.open) wantColl();
    if (d.dataset.key === "g-me" && d.open && !was) wantMe(true);
  }, true);
  $(".qr-file-db").addEventListener("change", (e) => {
    const f = e.target.files?.[0]; e.target.value = "";
    if (f && confirm("Load this file? Every current chat, card and memory is replaced by its contents.")) upStart(f);
  });
  $(".qr-file-att").addEventListener("change", (e) => {
    addFiles([...(e.target.files || [])]);
    e.target.value = "";
    if (state.imageIntent && state.pending.length && get("chat").kind === "studio") {
      state.imageIntent = false;
      input.value = "Fill in the character's appearance from the attached image (card_draft_update, field appearance), then briefly explain what you filled in.";
      $(".qr-form").requestSubmit();
    }
  });
  $(".qr-file-att").addEventListener("cancel", () => { state.imageIntent = false; });
  $(".qr-speaker-bar").addEventListener("input", (e) => {
    if (e.target.classList.contains("qr-spk-q")) { state.spkQ = e.target.value; filterSpk(e.target.value.toLowerCase()); }
  });
  $(".qr-speaker-bar").addEventListener("change", (e) => {
    if (e.target.classList.contains("qr-single")) send("settings", { group_mode: e.target.checked ? "single" : null });
  });
  $(".qr-file-card").addEventListener("change", async (e) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) send("card_import", { b64: await readB64(f), name: f.name }); });
  $(".qr-file-avatar").addEventListener("change", async (e) => {
    const f = e.target.files?.[0]; e.target.value = "";
    const form = el.querySelector(".qr-drawer .qr-card-form");
    if (f && form) send("card_save", { card_id: Number(form.dataset.card), data: collectCard(form), avatar: await readB64(f), version: Number(form.dataset.version) });
  });
  // typing in a card form marks it as having unsaved edits
  const markDirty = (e) => { const f = e.target.closest && e.target.closest(".qr-card-form"); if (f && !e.target.closest(".qr-lore-edit, .qr-tl, .qr-version-sel")) state.formDirty = Number(f.dataset.card); };
  const leaveForm = () => {
    if (state.formDirty && state.formDirty === state.cardView && !confirm("The card has unsaved changes. Leave and discard them?")) return false;
    if (state.formDirty === state.cardView) state.formDirty = null;
    return true;
  };
  listen("input", markDirty);
  // pointing at a story paragraph that has no Indonesian version yet asks for one (once per reply)
  listen("mouseover", (e) => {
    const p = e.target.closest && e.target.closest(".qr-para");
    if (!p || p.querySelector(".qr-trid")) return;
    const root = Number((p.closest(".qr-msg") || {}).dataset?.root);
    if (root && ((get("chat").settings || {}).tr_id || "auto") !== "off") askTr(root, false);
  });
  listen("change", (e) => { if (e.target.classList && e.target.classList.contains("fm-fame")) fameCount(); });
  listen("change", markDirty);
  dbody.addEventListener("change", (e) => {
    const t = e.target;
    if (t.classList.contains("qr-know-holder")) send("knowledge", { holder: t.value });
    if (t.classList.contains("qr-trace-kind")) { state.traceKind = t.value; askTrace(); renderTrace(); }
    if (t.classList.contains("qr-ctx-sel")) state.modelCtx = Number(t.value);
    else if (t.classList.contains("qr-mtp")) state.modelMtp = t.checked;
    else if (t.classList.contains("qr-emb")) state.modelEmb = t.checked;
    else if (t.classList.contains("qr-emb-model")) state.modelEmbModel = t.value;
  });
  dbody.addEventListener("input", (e) => {
    const t = e.target;
    if (t.dataset.smp && t.type === "range") t.nextElementSibling.textContent = t.value;
    if (t.classList.contains("qr-lib-filter")) {
      state.libFilter = t.value; clearTimeout(state.lf);
      // only the library list is redrawn, and only while it is still on screen
      state.lf = setTimeout(() => {
        if (drawer.hidden || state.tab !== "cards" || !dbody.querySelector(".qr-lib-filter")) return;
        const f = rootActive(), had = !!(f && f.classList && f.classList.contains("qr-lib-filter")), pos = had ? f.selectionStart : 0;
        dbody.innerHTML = tabCards();
        const n = dbody.querySelector(".qr-lib-filter");
        if (n && had) { n.focus(); n.setSelectionRange(pos, pos); }
      }, 200);
    }
  });
  dbody.addEventListener("change", (e) => {
    const t = e.target;
    if (t.dataset.set) {
      const v = t.type === "checkbox" ? t.checked : t.type === "number" || "num" in t.dataset ? (t.value === "" ? null : Number(t.value)) : t.value || null;
      send("settings", { [t.dataset.set]: v });
      if (t.dataset.set === "learn") { state.learn = !!v; el.classList.toggle("learn", state.learn); els.clear(); list.innerHTML = ""; renderHistory(); }
      if (t.dataset.set === "tr_hover") el.classList.toggle("trhover", !!v);
      if (LEARN_KEYS.has(t.dataset.set)) {
        state.setOv[t.dataset.set] = v;  // takes effect now; the server's copy arrives with the next chat update
        if (applyLearn()) renderHistory();
        if (t.dataset.set === "stt_engine") renderDrawer();
      }
    } else if (t.classList.contains("qr-lc-pref")) { setPref("qr-lc", t.checked ? "1" : "0"); applyLearn(); if (!t.checked) closeCard(); }
    else if (t.classList.contains("qr-reader-sel")) ask("reader_set", "game", { lang: t.dataset.lang === "en" ? "en" : t.dataset.lang === "de" ? "de" : gameLang(), value: Number(t.value) });
    else if (t.classList.contains("qr-dlang")) { setPref("qr-dlang", t.value); syncMic(); }
    else if (t.classList.contains("qr-bench-ver")) state.benchVer = t.value;
    else if (t.classList.contains("qr-bench-a") || t.classList.contains("qr-bench-b")) {
      // the table only (the selects keep focus): which runs are compared
      if (t.classList.contains("qr-bench-a")) state.benchA = t.value; else state.benchB = t.value;
      const box = dbody.querySelector(".qr-bench-cmp"), cp = dbody.querySelector('[data-act="bench-copy"]'), [, b] = benchPair(state.game);
      if (box) box.innerHTML = benchCmpHTML(state.game);
      if (cp && b) { cp.dataset.id = b.id; cp.setAttribute("aria-label", `Copy the result of ${benchName(b)} as JSON`); }
    }
    else if (t.dataset.smp) {
      const s = { ...((get("chat").settings || {}).sampling || {}) };
      if (t.value === "") delete s[t.dataset.smp]; else s[t.dataset.smp] = Number(t.value);
      send("settings", { sampling: s });
    } else if (t.classList.contains("qr-model-sel")) { state.modelSel = t.value; dbody.innerHTML = tabModel(); }
    else if (t.classList.contains("qr-version-sel") && t.value) { const form = t.closest(".qr-card-form"); send("card_version", { card_id: Number(form.dataset.card), version: Number(t.value) }); }
    else if (t.classList.contains("qr-mem-q")) send("memory", { q: t.value });
  });
  modal.addEventListener("click", (e) => { if (e.target === modal) askCloseModal(); });
  // Copy: the Clipboard API needs https or localhost; on plain http (a LAN address) a hidden field and the copy
  // command do it, and when nothing works the toast says so.
  async function copyText(text) {
    try { if (navigator.clipboard && navigator.clipboard.writeText) { await navigator.clipboard.writeText(text); return true; } } catch (e) { /* not allowed here: try the old way */ }
    const ta = document.createElement("textarea"), back = rootActive();
    ta.value = text; ta.setAttribute("readonly", ""); ta.setAttribute("aria-hidden", "true");
    ta.style.cssText = "position:fixed;top:0;left:0;width:1px;height:1px;opacity:0;";
    document.body.appendChild(ta);
    let ok = false;
    try { ta.select(); ok = !!document.execCommand("copy"); } catch (e) { ok = false; }
    ta.remove();
    if (back && back.isConnected && typeof back.focus === "function") back.focus({ preventScroll: true });
    return ok;
  }

  listen("click", (e) => {
    const chatRow = e.target.closest(".qr-chat");
    const btn = e.target.closest("[data-act]");
    const q = e.target.closest(".qq");
    // the line card closes on a click outside it and its line; an open hard-word meaning closes on any other click
    if (state.lc && !e.target.closest(".qr-lc") && q !== state.lc.q) closeCard();
    const hard = e.target.closest(".qr-hard");
    el.querySelectorAll(".qr-hard.on").forEach((h) => { if (h !== hard) h.classList.remove("on"); });
    if (hard && !btn) { tipFix(hard); hard.classList.toggle("on"); if (hard.classList.contains("on")) hoverSig(hard); return; }
    if (!btn && chatRow) { send("select", { chat_id: Number(chatRow.dataset.chat) }); el.classList.remove("side-open"); return; }
    if (e.target.closest("input.cz, .cz-ans")) return;
    if (!btn && q && inChat(q)) { lineClick(q, false); return; }
    if (!btn && q && state.learn) { send("learn", { text: q.textContent.replace(/^["“„«]|["”“»]$/g, "") }); return; }
    if (!btn) return;
    const act = btn.dataset.act, id = btn.dataset.id ? Number(btn.dataset.id) : null;
    const row = btn.closest("[data-id]");
    const mid = id || (row ? Number(row.dataset.id) : null);
    // the server refuses these while a reply is written: say why here instead of a click that does nothing
    if (model.get("busy") && ((BUSY_ACTS.has(act) && list.contains(btn)) || ["goto", "jump-to", "studio-go", "continue-new", "load-db"].includes(act))) {
      toast(BUSY_HINT, "warn"); return;
    }
    switch (act) {
      case "select-chat": send("select", { chat_id: id }); el.classList.remove("side-open"); break;
      case "new": send("new", { kind: btn.dataset.kind }); break;
      case "studio": closeModal(); state.wizard = false; send("studio_start"); break;
      case "story-wizard": storyWizard(); break;
      case "toggle-side": el.classList.toggle("side-open"); break;
      case "rename-chat": { e.stopPropagation(); const t = prompt("Chat name:", (model.get("chats") || []).find((c) => c.id === id)?.title || ""); if (t) send("rename", { chat_id: id, title: t }); break; }
      case "delete-chat": e.stopPropagation(); if (confirm("Delete this chat and all its messages? This cannot be undone.")) send("delete_chat", { chat_id: id }); break;
      case "save-db": downStart(); break;
      case "reload-page": keepForReload(); reloadPage(); break;
      case "load-db": $(".qr-file-db").click(); break;
      case "attach": $(".qr-file-att").click(); break;
      case "unpend": state.pending.splice(Number(btn.dataset.i), 1); renderPending(); break;
      case "impersonate": send("impersonate", { hint: input.value.trim() }); break;
      case "jump": fol.jump(); break;
      case "load-more": send("load_more"); break;
      case "compact": if (confirm("Condense the old context now? This can take several minutes for a long chat.")) send("compact"); break;
      case "open-tab": openDrawer(btn.dataset.tab); break;
      case "close-drawer": drawer.hidden = true; break;
      case "tab": if (btn.dataset.tab !== state.tab && state.tab === "cards" && !leaveForm()) break; openDrawer(btn.dataset.tab); break;
      case "close-modal": askCloseModal(); break;
      case "gm-view": { e.preventDefault(); const p = get("panels");
        if (p.gm_view || confirm("GM mode shows every character's plans, attitudes and thoughts (spoilers). Show them?")) send("settings", { gm_view: !p.gm_view }); break; }
      case "toggle-world": state.open.has("world") ? state.open.delete("world") : state.open.add("world"); renderPanels(); break;
      case "time-skip": if (confirm(`Skip ahead ${skipLabel(btn.dataset.label)}?`)) send("time_skip", { label: btn.dataset.label }); break;
      case "copy": { const it = hist.items.find((x) => x.id === mid || (x.ids || []).includes(mid));
        copyText(it ? it.content : "").then((ok) => (ok ? toast("Copied.") : toast("Could not copy here. Select the text and press Ctrl+C.", "warn"))); break; }
      case "edit": {
        const it = hist.items.find((x) => x.id === mid || x.answer_id === mid);
        const text = it ? (it.kind === "bot" ? (it.edit_text ?? it.content) : it.content) : "";
        openModal("Edit message", `<textarea class="qr-edit-text" rows="10" dir="auto" aria-label="Message text">${esc(text)}</textarea>
          <div class="qr-help">${it && it.kind === "user" ? "Creates a new branch and regenerates the reply from here." : "Saves a new version of this message."}</div>
          <div class="qr-flag qr-edit-busy" role="status" ${model.get("busy") ? "" : "hidden"}>${icon("warn")}<span>A reply is being written. Wait for it to finish or click Stop, then Save. Your text stays here.</span></div>
          <button class="qr-btn qr-primary" data-act="edit-save" data-id="${Number(mid)}">Save</button>`);
        break;
      }
      // the window closes once Python took the edit; refused (a reply started meanwhile) it stays open with the text
      case "edit-save": {
        const ta = modalBody.querySelector(".qr-edit-text"), hint = modalBody.querySelector(".qr-edit-busy");
        if (!ta || state.editSave) break;
        if (model.get("busy")) { if (hint) hint.hidden = false; break; }
        btn.disabled = true; btn.textContent = "Saving…";
        state.editSave = { seq: send("edit", { mid: id, text: ta.value }), refused: "", btn, hint };
        break; }
      case "reroll": send("reroll", { mid }); break;
      case "continue": send("continue", { mid }); break;
      case "swipe": send("swipe", { mid: id, dir: Number(btn.dataset.dir) }); break;
      case "delete": if (confirm("Delete this message and every reply after it on this branch?")) send("delete_msg", { mid }); break;
      case "branch": send("branch", { mid }); break;
      case "pin": { const it = hist.items.find((x) => x.id === mid || x.answer_id === mid); send("pin", { mid, on: !(it && it.pinned) }); break; }
      case "chapter": { const t = prompt("Chapter title:"); if (t) send("chapter", { mid, title: t }); break; }
      case "fact-check": send("fact_check", { mid }); break;
      case "continuity": send("continuity", { mid }); break;
      case "guard": send("guard", { mid }); break;
      case "choose": {  // one choice per reply: a double click sends it once
        const box = btn.closest(".qr-choices"), root = (btn.closest(".qr-msg") || {}).dataset?.root || "";
        if (!guard(`choose-${root}`, 4000)) break;
        if (box) box.querySelectorAll('[data-act="choose"], [data-act="choose-edit"]').forEach((b) => { b.disabled = true; });
        send("choose", { text: btn.dataset.text }); fol.jump(); break; }
      case "tr-toggle": {
        state.trOpen.has(id) ? state.trOpen.delete(id) : state.trOpen.add(id);
        const msg = btn.closest(".qr-msg");
        if (msg) msg.classList.toggle("tr-open", state.trOpen.has(id));
        btn.classList.toggle("on", state.trOpen.has(id));
        const it = hist.items.find((x) => x.root === id);
        if (state.trOpen.has(id) && it && !it.tr_id) askTr(id, true);
        break; }
      case "why": { const it = hist.items.find((x) => x.kind === "bot" && x.id === id); if (it) toggleWhy(it); break; }
      case "trace-refresh": askTrace(); break;
      case "signals-copy":  // once at a time; again after 30 s when the answer got lost
        if (state.sigWait && Date.now() - state.sigWait < 30000) break;
        state.sigText = ""; state.sigWait = Date.now(); ask("signals_dump", "signals_dump"); renderSignals(); break;
      case "trace-copy": { const t = state.trace;
        if (!t || t.error) { toast("Nothing to copy yet.", "warn"); break; }
        copyText(JSON.stringify({ kind: t.kind || "", summary: t.summary || {}, by_kind: t.by_kind || {}, turns: t.turns || [], other: t.other || [] }, null, 1))
          .then((ok) => (ok ? toast("Trace copied (JSON).") : toast("Could not copy here. Select the text and press Ctrl+C.", "warn"))); break; }
      case "wordorder": {
        const k = normLine(btn.dataset.text);
        if (state.wo.has(k)) { openModal("Word order", woHTML(state.wo.get(k))); break; }
        state.woModal = k; send("wordorder", { text: btn.dataset.text }); toast("Breaking the sentence down…"); break; }
      // learning
      case "say-line": { const p = btn.previousElementSibling; if (p && p.classList.contains("qq")) sayLine(p); break; }
      case "say-para": {
        const it = itemOf(btn), p = btn.closest(".qr-para"), pi = Number(btn.dataset.pi);
        if (!it) break;
        speak(dramaSegs(it.content, state.pitches).filter((s) => s.pi === pi), {
          onSeg: (s) => { if (p) p.classList.add("reading"); if (s.lang === "de") markHeard(s.text); },
          onEnd: () => { if (p) p.classList.remove("reading"); } });
        break; }
      case "say-id": { const tr = btn.closest(".qr-trid"); if (tr) speak([{ text: tr.textContent.trim(), lang: "id" }]); break; }
      case "say-text": { const lang = btn.dataset.lang || "de"; if (lang === "de") markHeard(btn.dataset.text); speak([{ text: btn.dataset.text || "", lang }]); break; }
      case "drama": { const it = itemOf(btn); if (it) playDrama(it); break; }
      case "lc-close": closeCard(true); break;
      case "lc-say": if (state.lc) sayLine(state.lc.q); break;
      case "lc-switch": if (state.lc) { state.swWait = ask("switch_subject", "switch", { text: state.lc.text }); toast("Switching the subject…"); } break;
      case "lc-save": if (state.lc) {
        const c = state.lc, wo = state.wo.get(c.text);
        send("save_card", { kind: "sentence", term: c.text, translation: c.en || (wo ? (wo.en || []).map((x) => x.text).join(" ") : "") || c.id, note: c.id || (wo ? (wo.id || []).map((x) => x.text).join(" ") : ""), example: "" }); }
        break;
      case "lc-shadow": if (state.lc) { const c = state.lc; closeCard(); openModal("Shadow", shadowHTML(c.text, "de", c.en || c.id)); } break;
      case "lc-explain": if (state.lc) send("learn", { text: state.lc.text }); break;
      case "lc-wo": if (state.lc) { askWo(state.lc.text, true); renderCard(); } break;
      case "lc-wo-full": { const wo = state.lc && state.wo.get(state.lc.text); if (wo) { closeCard(); openModal("Word order", woHTML(wo)); } break; }
      case "sh-play": { const box = btn.closest(".qr-shadow"), lang = box.dataset.lang === "en" ? "en" : "de"; if (lang === "de") markHeard(speechOf(box.dataset.text)); speak([{ text: speechOf(box.dataset.text), lang }]); break; }
      case "sh-go": shadowGo(btn.closest(".qr-shadow")); break;
      case "save-mistake": {
        const c = btn.dataset.src === "ch" ? state.ch && state.ch.result
          : btn.dataset.src === "boss" ? state.boss && state.boss.result && state.boss.result.reply_fix : (findItem(id) || {}).correction;
        if (c) send("save_card", { kind: "mistake", term: c.original || "", translation: c.corrected || "", note: (c.why || []).join(" "), example: c.natural || "" });
        break; }
      case "help-write": {
        const t = input.value.trim();
        if (!t) { toast("Write your idea in the message box first, in any language.", "warn"); input.focus(); break; }
        askHw(t); break; }
      case "hw-retry": if (state.hw && state.hw.input) askHw(state.hw.input); break;
      case "hw-close": if (state.hw) clearTimeout(state.hw.timer); state.hw = null; renderHw(); break;
      case "hw-insert": {
        const h = state.hw, o = h && (h.options || [])[Number(btn.dataset.i)];
        if (!o) break;
        input.value = [h.action, o.text].map((x) => String(x || "").trim()).filter(Boolean).join(" ");
        state.ins.set(String(get("chat").id || ""), []); addInserted(h.action, o.text);
        grow(); input.focus(); state.hw = null; renderHw(); break; }
      case "dictate": dictate(); break;
      case "deck-kind": state.deckKind = btn.dataset.kind || "all"; renderDrawer(); break;
      case "session": state.sessWait = ask("session", "session"); toast("Preparing the session…"); break;
      case "ss-grade": { const S = state.sess; if (!S || !guard("ss-grade", 700)) break; send("vocab_review", { vid: id, grade: Number(btn.dataset.grade) }); S.graded++; S.i++; S.show = false; sessRender(); break; }
      case "ss-listen": {
        const S = state.sess, st = S && S.steps[S.i];
        if (!st || !st.l) break;
        markHeard(st.l.text); speak([{ text: speechOf(st.l.text), lang: "de" }]);
        if (!S.heard.has(S.i)) { S.heard.add(S.i); send("skill_add", { lang: "de", skill: "listen", points: 1 }); }
        break; }
      case "ss-show": if (state.sess) { state.sess.show = !state.sess.show; sessRender(); } break;
      case "ss-next": if (state.sess) { state.sess.i++; state.sess.show = false; sessRender(); } break;
      case "ch-start": {
        const lang = btn.dataset.lang === "en" ? "en" : "de", ch = { loading: true, lang };
        if (state.ch) clearTimeout(state.ch.timer);
        ch.req = ask("challenge", "challenge", { lang });
        ch.timer = setTimeout(() => { if (state.ch === ch && ch.loading) { state.ch = { error: "No line came back. Try again.", lang }; if (state.tab === "learn") renderDrawer(); } }, 90000);
        state.ch = ch; renderDrawer(); break; }
      case "ch-check": {
        const ch = state.ch, ta = dbody.querySelector(".qr-ch-answer");
        if (!ch || !ch.q || !ta) break;
        const ans = ta.value.trim();
        if (!ans) { toast("Write your answer first.", "warn"); ta.focus(); break; }
        if (ch.checking) break;
        ch.answer = ans; ch.checking = true; ch.checkErr = "";
        ta.blur();  // the result redraws this section, which waits while the field has focus
        btn.disabled = true; btn.textContent = "Checking…";
        ask("challenge_check", "challenge_result", { answer: ans, ref: ch.q.ref, lang: ch.q.lang, prompt_id: ch.q.prompt_id });
        clearTimeout(ch.timer);
        ch.timer = setTimeout(() => { if (state.ch === ch && ch.checking) { ch.checking = false; ch.checkErr = "No answer came back. Try again."; if (state.tab === "learn") renderDrawer(); } }, 90000);
        break; }
      case "stt-install": send("stt_install"); toast("Installing Whisper in the background. This takes a few minutes the first time."); break;
      case "choose-edit": input.value = btn.dataset.text; grow(); input.focus(); break;
      case "think-follow": { const box = btn.parentElement.querySelector(".qr-think-box"); thinkFollow = true; btn.hidden = true; box.scrollTop = box.scrollHeight; break; }
      case "think-full": { const d = btn.closest(".qr-think"); d.classList.toggle("full"); btn.textContent = d.classList.contains("full") ? "Collapse" : "Show full"; break; }
      case "quick": {  // a double click sends the request once
        if (!guard("quick")) break;
        const box = btn.closest(".qr-studio-quick");
        if (box) { box.querySelectorAll('[data-act="quick"]').forEach((b) => { b.disabled = true; }); setTimeout(() => box.querySelectorAll('[data-act="quick"]').forEach((b) => { b.disabled = false; }), 2500); }
        send("send", { text: btn.dataset.text }); break; }
      case "studio-card": state.formDirty = null; state.studioCard = id; send("card_open", { card_id: id }); break;
      case "card-reload": state.formDirty = null; renderStudio(); if (state.tab === "cards") renderDrawer(); break;
      case "studio-finish": {
        const g = get("story").greetings || [];
        openModal("Start RP from Studio", `<label>Title<input class="sf-title" placeholder="Empty = from the scenario"></label>
          ${g.length ? `<label>Opening message<select class="sf-greet">${g.map((x, i) => `<option value="${i}">${i + 1}. ${esc(x.slice(0, 90))}</option>`).join("")}</select></label>` : ""}
          <button class="qr-btn qr-primary" data-act="studio-go">${icon("book")}Start</button>`);
        break;
      }
      case "studio-go": { const sel = el.querySelector(".sf-greet"); send("studio_finish", { title: el.querySelector(".sf-title").value, greeting: sel ? Number(sel.value) : 0 }); closeModal(); break; }
      case "studio-image": state.imageIntent = true; $(".qr-file-att").click(); break;
      case "studio-tidy": openModal("Tidy free text into cards", `<textarea class="qr-tidy" rows="12" placeholder="Paste a character, world or scenario description as it is"></textarea>
          <button class="qr-btn qr-primary" data-act="tidy-send">Tidy</button>`); break;
      case "tidy-send": { const t = el.querySelector(".qr-tidy").value.trim(); if (t) send("send", { text: `Tidy the following free text into the matching cards with card_draft_update (make new cards if needed, fill in as many fields as you can):\n\n${t}` }); closeModal(); break; }
      case "variations": { const f = el.querySelector(".qr-var-field"); if (f && state.studioCard) { send("variations", { card_id: state.studioCard, field: f.value }); toast("Making 3 alternatives…"); } break; }
      case "use-variation": { const v = state.variations; if (v) { send("card_field", { card_id: v.card_id, field: v.field, value: v.options[Number(btn.dataset.i)] }); closeModal(); } break; }
      case "note-view": send("note_view", { mid }); break;
      case "side-logs": send("side_logs"); break;
      case "notice-close": send("notice_clear"); break;
      case "compare": { const ids = [...el.querySelectorAll(".qr-cmp:checked")].map((i) => Number(i.value)); if (ids.length === 2) send("compare", { a: ids[0], b: ids[1] }); else toast("Pick exactly 2 branches.", "warn"); break; }
      case "card-save": { const form = btn.closest(".qr-card-form"); state.formDirty = null; send("card_save", { card_id: Number(form.dataset.card), data: collectCard(form), version: Number(form.dataset.version) }); break; }
      case "card-avatar": $(".qr-file-avatar").click(); break;
      case "card-export": { const form = btn.closest(".qr-card-form"); send("card_export", { card_id: Number(form.dataset.card), fmt: btn.dataset.fmt }); break; }
      case "card-delete": { const form = btn.closest(".qr-card-form"); if (confirm("Delete this card with its lore and timeline?")) { send("card_delete", { card_id: Number(form.dataset.card) }); state.cardView = null; } break; }
      case "card-new": send("card_new", { type: btn.dataset.type }); state.cardView = "new"; break;
      case "card-import": $(".qr-file-card").click(); break;
      case "open-card": if (!leaveForm()) break; state.formDirty = null; state.tab = "cards"; state.cardView = id; drawer.hidden = false; send("card_open", { card_id: id }); renderDrawer(); break;
      case "cards-back": if (!leaveForm()) break; state.formDirty = null; state.cardView = null; send("library"); renderDrawer(); break;
      case "schema": send("schema_get", { type: btn.dataset.type }); break;
      case "schema-save": send("schema_save", { schema: el.querySelector(".qr-schema-text").value }); break;
      case "row-add": { const tbl = btn.closest(".qr-table"); state.formDirty = Number(btn.closest(".qr-card-form").dataset.card); const n = Number(tbl.dataset.cols); const r = document.createElement("div"); r.className = "qr-trow"; r.innerHTML = Array(n).fill("<input>").join("") + `<button class="qr-icon qr-xs" data-act="row-del">${icon("x")}</button>`; tbl.insertBefore(r, btn); break; }
      case "style-suggest": { const ta = btn.closest(".qr-field").querySelector("textarea[data-field]");
        const have = new Set(ta.value.split("\n").map((x) => x.trim()).filter(Boolean)), add = STYLE_SUGGEST.filter((x) => !have.has(x));
        if (!add.length) { toast("All suggestions are already in this field."); break; }
        ta.value = (ta.value.trim() ? ta.value.trimEnd() + "\n" : "") + add.join("\n");
        ta.dispatchEvent(new Event("input", { bubbles: true }));
        toast(`${add.length} ${add.length === 1 ? "suggestion" : "suggestions"} added to the field. Change or delete them as you like, then Save.`); break; }
      case "row-del": state.formDirty = Number(btn.closest(".qr-card-form").dataset.card); btn.closest(".qr-trow").remove(); break;
      case "lore-save": { const box = btn.closest(".qr-lore-edit"), form = btn.closest(".qr-card-form"); const v = (c) => box.querySelector(c).value;
        if (!v(".le-title").trim()) { toast("The lore title is empty.", "warn"); break; }
        send("lore_save", { card_id: Number(form.dataset.card), title: v(".le-title"), text: v(".le-text"), keys: v(".le-keys"), kind: v(".le-kind") || "istilah", core: box.querySelector(".le-core").checked, entry_id: box.dataset.entry ? Number(box.dataset.entry) : null, known_to: v(".le-known") }); break; }
      case "lore-del": { const box = btn.closest(".qr-lore-edit"), form = btn.closest(".qr-card-form"); send("lore_delete", { card_id: Number(form.dataset.card), entry_id: Number(box.dataset.entry) }); break; }
      case "tl-save": { const r = btn.closest(".qr-tl"), form = btn.closest(".qr-card-form"); send("timeline_save", { card_id: Number(form.dataset.card), at: r.querySelector(".tl-at").value, title: r.querySelector(".tl-title").value, text: r.querySelector(".tl-text").value, entry_id: r.dataset.entry ? Number(r.dataset.entry) : null }); break; }
      case "tl-del": { const r = btn.closest(".qr-tl"), form = btn.closest(".qr-card-form"); send("timeline_delete", { card_id: Number(form.dataset.card), entry_id: Number(r.dataset.entry) }); break; }
      case "attach-card": { const cid = dbody.querySelector(".qr-attach-card").value; if (cid) send("story_attach", { card_id: Number(cid), role: dbody.querySelector(".qr-attach-role").value }); break; }
      case "detach": send("story_detach", { card_id: id, role: btn.dataset.role }); break;
      case "canon-save": { const box = btn.closest(".qr-canon"), ta = box.querySelector("textarea"), sec = box.dataset.sec || box.querySelector(".qr-canon-new").value.trim();
        if (sec) { send("canon", { section: sec, text: ta.value }); ta.defaultValue = ta.value; if (!box.dataset.sec) { ta.value = ta.defaultValue = ""; box.querySelector(".qr-canon-new").value = ""; } } break; }
      case "toc": { const h = hist, cid = get("chat").id;
        openModal("Chapters", (h.chapters || []).map((c) => `<button class="qr-libitem" data-act="jump-to" data-chat="${cid}" data-id="${c.id}">${icon("bookmark")}<b>${esc(c.title)}</b><span class="qr-muted">message ${c.n}</span></button>`).join("") || "No chapters yet. Mark one with /chapter or the chapter button on a reply."); break; }
      case "speaker": send("settings", { speaker: btn.dataset.name || null }); break;
      case "props-make": send("proposals_make"); break;
      case "fame-suggest": send("fame_suggest"); break;
      case "spk-mode": setSpk(btn.dataset.mode); break;
      case "fame-table": fameModal((get("story").cards || []).filter((x) => x.role === "character" || x.role === "persona")
        .map((x) => ({ card_id: x.id, name: x.name, fame: x.fame, fame_for: x.fame_for, persona: x.role === "persona" })), false); break;
      case "fame-save": {
        const items = [...$(".qr-modal-body").querySelectorAll(".qr-fame-row")].map((r) => ({ card_id: Number(r.dataset.card),
          fame: r.querySelector(".fm-fame").value, fame_for: r.querySelector(".fm-for").value.trim() }));
        send("fame_save", { items }); closeModal(); break; }
      case "prop-yes": case "prop-no": send("proposal", { pid: Number(btn.closest("[data-pid]").dataset.pid), accept: act === "prop-yes" }); break;
      case "thread-add": { const box = btn.closest(".qr-threads"), title = box.querySelector(".qr-thread-title").value.trim();
        if (title) { send("thread_add", { kind: box.querySelector(".qr-thread-kind").value, title, due: box.querySelector(".qr-thread-due").value.trim() });
          box.querySelector(".qr-thread-title").value = ""; box.querySelector(".qr-thread-due").value = ""; } break; }
      case "thread-close": send("thread_close", { tid: Number(btn.closest("[data-tid]").dataset.tid), status: btn.dataset.status }); break;
      case "note-done": send("note_status", { nid: Number(btn.closest("[data-nid]").dataset.nid), status: btn.dataset.status }); break;
      case "board-correct": { const inp = btn.closest(".qr-board").querySelector(".qr-correct-text"), t = inp.value.trim();
        if (t) { send("board_correct", { text: t }); inp.value = ""; } break; }
      case "board-sources": send("board_sources"); break;
      case "consist-start": { const box = btn.closest(".qr-consist");
        send("consist_start", { turns: Number(box.querySelector(".qr-consist-turns").value) || null, keep: box.querySelector(".qr-consist-keep").checked }); break; }
      case "consist-stop": send("consist_stop"); break;
      case "know-add": { const box = btn.closest(".qr-know"), t = box.querySelector(".qr-know-new").value.trim();
        if (t && state.know) { send("knowledge_add", { holder: state.know.holder, text: t, kind: box.querySelector(".qr-know-kind").value });
          box.querySelector(".qr-know-new").value = ""; } break; }
      case "know-save": { const row = btn.closest("[data-kid]"), ta = row.querySelector(".qr-know-text");
        if (!state.know) break;
        send("knowledge_edit", { kid: Number(row.dataset.kid), holder: state.know.holder, text: ta.value,
          truth: row.querySelector(".qr-know-truth").value });
        ta.defaultValue = ta.value; break; }
      case "know-del": if (!state.know) break;
        if (!hist.total && !confirm("This chat has no messages yet, so this memory is deleted for good. Continue?")) break;
        send("knowledge_delete", { kid: Number(btn.closest("[data-kid]").dataset.kid), holder: state.know.holder }); break;
      case "know-restore": if (state.know) send("knowledge_restore", { kid: Number(btn.closest("[data-kid]").dataset.kid), holder: state.know.holder }); break;
      case "nf-save": { const ta = dbody.querySelector(".qr-nf"); send("never_forget", { items: ta.value.split("\n") }); ta.defaultValue = ta.value; break; }
      case "apply-now": send("apply_now"); break;
      case "continue-new": if (confirm("Continue this story in a new chat (the chronicle and the last scene come along)?")) send("continue_new"); break;
      case "branches": send("branches"); break;
      case "goto": send("goto", { mid: id }); closeModal(); break;
      case "prompt-view": send("prompt_view"); break;
      case "recall-test": send("recall_test"); toast("Recall test running…"); break;
      case "export": send("export", { fmt: btn.dataset.fmt }); break;
      case "save-system": { const ta = dbody.querySelector("[data-system]"); send("settings", { system: ta.value }); ta.defaultValue = ta.value; break; }
      case "smp-reset": send("settings", { sampling: {} }); break;
      case "mem-del": send("memory_delete", { mid: id }); break;
      case "mem-undo": send("memory_undo", { log_id: id }); break;
      case "model-start": {
        const em = dbody.querySelector(".qr-emb-model").value, on = dbody.querySelector(".qr-emb").checked, run = get("server").embed_model;
        if (on && run && em !== run && !confirm(`Switch embedder ${run} → ${em}? Every vector is rebuilt in the background; until then search by meaning uses keywords only.`)) break;
        send("model_switch", { preset: dbody.querySelector(".qr-model-sel").value, ctx: Number(dbody.querySelector(".qr-ctx-sel").value), mtp: dbody.querySelector(".qr-mtp").checked, embed: on, embed_model: em }); break; }
      case "model-stop": if (confirm("Stop the model server?")) send("model_stop"); break;
      case "review": {  // one grade per card: the buttons wait for the next card
        if (!guard(`review-${id}`, 5000)) break;
        const f = btn.closest(".qr-flash");
        if (f) f.querySelectorAll('[data-act="review"]').forEach((b) => { b.disabled = true; });
        send("vocab_review", { vid: id, grade: Number(btn.dataset.grade) }); break; }
      case "correct": btn.disabled = true; btn.textContent = "Correcting…"; send("correct", { mid: id });
        setTimeout(() => { if (btn.isConnected) { btn.disabled = false; btn.textContent = "Try again"; } }, 60000); break;
      case "vocab-del": send("vocab_delete", { vid: id }); break;
      // game mode
      case "chunk": insertAtCaret(btn.dataset.text); break;
      case "quest-min": setPref("qr-qmin", questMin() ? "0" : "1"); renderQuest(); renderPhrases(); { const t = $(".qr-quest-tog"); if (t) t.focus({ preventScroll: true }); } break;
      case "game-toggle": { const g = state.game, on = !(g && g.on); if (!guard("game-toggle", 1200)) break;
        ask("game_set", "game", { on }); if (g) { g.on = on; renderGame(); } break; }
      case "g-adjust": { const dir = btn.dataset.dir === "harder" ? "harder" : "easier", lang = ["de", "en"].includes(btn.dataset.lang) ? btn.dataset.lang : gameLang();
        if (!guard(`g-adjust-${lang}-${dir}`, 1500)) break;
        const L = LANG_NAMES[lang] || "German";
        ask("reader_adjust", "game", { lang, direction: dir });
        toast(dir === "easier" ? `Got it: simpler ${L} from the next reply.` : `Got it: a bit more ${L} from the next reply.`); break; }
      case "qt-run": { if (qtRunning(state.game) || !guard("qt-run", 1500)) break;
        state.qtStop = false; state.qtWait = ask("quality_test", "quality_test", { rounds: QT_ROUNDS }); state.open.add("g-quality"); renderPlay('[data-act="qt-stop"]');
        clearTimeout(state.qtTimer); state.qtTimer = setTimeout(() => { if (state.qtWait) { state.qtWait = 0; renderPlay(); failToast("The quality test did not start. Try again."); } }, 30000); break; }
      case "qt-stop": if (state.qtStop) break;
        state.qtStop = true; ask("quality_test_stop", "quality_test"); renderPlay('[data-act="qt-stop"]'); break;
      case "bench-run": { if (benchRunning(state.game) || qtRunning(state.game) || !guard("bench-run", 1500)) break;
        const sel = dbody.querySelector(".qr-bench-ver"), version = sel && BENCH_VERSIONS.some(([k]) => k === sel.value) ? sel.value : "auto";
        state.benchVer = version; state.benchStop = false; state.benchWait = ask("bench", "bench", { version }); state.open.add("g-quality"); renderPlay('[data-act="bench-stop"]');
        clearTimeout(state.benchTimer); state.benchTimer = setTimeout(() => { if (state.benchWait) { state.benchWait = 0; renderPlay(); failToast("The bench did not start. Try again."); } }, 30000); break; }
      case "bench-stop": if (state.benchStop) break;
        state.benchStop = true; ask("bench_stop", "bench"); renderPlay('[data-act="bench-stop"]'); break;
      case "bench-copy": { const id = btn.dataset.id; if (!id || !guard(`bench-copy-${id}`, 1500)) break;
        state.benchCopy = ask("bench_result", "bench_result", { id }); break; }
      case "bandit-toggle": { const g = state.game; if (!g || !guard("bandit-toggle", 1200)) break;
        const on = promptsOf(g).on === false; ask("bandit_set", "game", { on }); g.prompts = { ...promptsOf(g), on };
        renderPlay('[data-act="bandit-toggle"]'); break; }
      case "tuning-reset": { if (btn.getAttribute("aria-disabled") === "true" || !guard("tuning-reset", 1500)) break;
        ask("tuning_reset", "game"); toast("Tuning reset: every threshold is back at its start."); break; }
      case "qt-copy": { const t = qtOf(state.game); if (!t) break;
        copyText(JSON.stringify(t, null, 2)).then((ok) => (ok ? toast("Copied.") : toast("Could not copy here. Select the text and press Ctrl+C.", "warn"))); break; }
      case "quest-new": { if (state.questWait) break; const lang = ["de", "en"].includes(btn.dataset.lang) ? btn.dataset.lang : gameLang();
        state.questLang = lang; state.questWait = ask("quest_new", "quest", { lang }); renderPlay(); }
        clearTimeout(state.questTimer); state.questTimer = setTimeout(() => { if (state.questWait) { state.questWait = 0; renderPlay(); } }, 90000); break;
      case "en-toggle": { const g = state.game; if (!g || !guard("en-toggle", 1200)) break;
        const en = !g.en_on; ask("game_set", "game", { on: true, en }); g.en_on = en; renderGame(); break; }
      case "rb-lang": { const l = btn.dataset.lang; if (!["de", "en"].includes(l)) break;
        if (!state.rb || state.rb.lang !== l) state.rb = rbNew(l);
        renderPlay(`[data-act="rb-lang"][data-lang="${l}"]`); break; }
      case "rb-next": { const lang = btn.dataset.lang === "de" ? "de" : "en";
        if (state.rb && state.rb.lang === lang && state.rb.wait) break;
        const R = state.rb = state.rb && state.rb.lang === lang ? state.rb : rbNew(lang);
        R.err = ""; R.wait = ask("rebuild_next", "rebuild", { lang }); renderPlay();
        clearTimeout(state.rbTimer); state.rbTimer = setTimeout(() => { if (state.rb === R && R.wait) { R.wait = 0; renderPlay(); failToast("No sentence came back. Try again."); } }, 30000); break; }
      case "rb-put": { const R = state.rb, i = Number(btn.dataset.i); if (!R || !R.d || R.result || !(i >= 0) || R.line.includes(i)) break;
        const pool = [...btn.parentNode.querySelectorAll('[data-act="rb-put"]')], k = pool.indexOf(btn), nx = pool[k + 1] || pool[k - 1];
        R.line.push(i); R.err = "";
        renderPlay(nx ? `.qr-rb-pool [data-i="${nx.dataset.i}"]` : '[data-act="rb-check"]'); break; }
      case "rb-back": { const R = state.rb, k = Number(btn.dataset.i); if (!R || !R.d || R.result || !(k >= 0) || k >= R.line.length) break;
        const i = R.line.splice(k, 1)[0]; R.err = "";
        renderPlay(R.line.length ? `.qr-rb-line [data-i="${Math.min(k, R.line.length - 1)}"]` : `.qr-rb-pool [data-i="${i}"]`); break; }
      case "rb-check": case "rb-show": { const R = state.rb; if (!R || !R.d || R.result || R.checking) break;
        const n = (R.d.chunks || []).length;
        if (act === "rb-check" && R.line.length !== n) break;
        const order = act === "rb-check" ? R.line.slice() : [...R.line, ...[...Array(n).keys()].filter((i) => !R.line.includes(i))];
        R.reveal = act === "rb-show"; R.err = ""; R.checking = ask("rebuild_check", "rebuild_result", { id: R.d.id, order }); renderPlay();
        clearTimeout(state.rbTimer); state.rbTimer = setTimeout(() => { if (state.rb === R && R.checking) { R.checking = 0; renderPlay(); failToast("No answer came back. Try again."); } }, 30000); break; }
      case "quest-claim": { const qid = btn.dataset.qid; if (!qid || state.claimWait || !guard(`claim-${qid}`, 3000)) break;
        state.claimQid = qid; state.claimWait = ask("quest_claim", "quest_claim", { qid });
        const sel = `${btn.closest(".qr-quest") ? ".qr-quest" : ".qr-play"} [data-act="quest-claim"][data-qid="${qid}"]`;
        renderGame();
        { const nb = $(sel); if (nb && rootActive() !== nb) nb.focus({ preventScroll: true }); }
        clearTimeout(state.claimTimer); state.claimTimer = setTimeout(() => { if (state.claimWait) { state.claimWait = 0; renderGame(); failToast("No answer came back. Try again."); } }, 90000); break; }
      case "copy-misses": { const ms = missesOf(state.game);
        copyText(ms.map((x) => JSON.stringify(x)).join("\n")).then((ok) => (ok ? toast(`Copied ${fmtN(ms.length)} ${ms.length === 1 ? "line" : "lines"}.`) : toast("Could not copy here. Select the text and press Ctrl+C.", "warn"))); break; }
      case "quest-skip": { const qid = btn.dataset.qid; if (!qid || !guard(`skip-${qid}`, 3000)) break;
        ask("quest_skip", "game", { qid }); break; }
      // the reader: comprehension quests, the quick question, goals
      case "quest-listen": { const q = activeQuest(btn.dataset.qid); if (!q || !q.phrase) break;
        markHeard(String(q.phrase)); speak([{ text: String(q.phrase), lang: qLangOf(q) }]); break; }
      case "quest-pick": { const qid = btn.dataset.qid, i = Number(btn.dataset.i);
        if (!qid || !(i >= 0) || state.pickWait || !activeQuest(qid)) break;
        state.pickWait = qid; state.pickFrom = btn.closest(".qr-quest") ? "s" : "p";
        ask("quest_answer", "quest_answer", { qid, choice: i });
        const sel = `${state.pickFrom === "s" ? ".qr-quest" : ".qr-play"} [data-act="quest-pick"][data-qid="${CSS.escape(qid)}"][data-i="${i}"]`;
        renderGame();
        { const nb = $(sel); if (nb && rootActive() !== nb) nb.focus({ preventScroll: true }); }
        clearTimeout(state.pickTimer); state.pickTimer = setTimeout(() => { if (state.pickWait) { state.pickWait = null; renderGame(); failToast("No answer came back. Try again."); } }, 30000); break; }
      case "quiz-pick": { const root = Number(btn.dataset.root), i = Number(btn.dataset.i);
        if (!(root > 0) || !(i >= 0) || btn.getAttribute("aria-disabled") === "true" || state.quizWait.has(root)) break;
        state.quizWait.set(root, Date.now());
        send("quiz_answer", { root, choice: i });  // no request id: answers to two replies' questions both count
        renderHistory();
        clearTimeout(state.quizTimer); state.quizTimer = setTimeout(() => { if (state.quizWait.size) { state.quizWait.clear(); renderHistory(); failToast("No answer came back. Try again."); } }, 30000); break; }
      case "quiz-dismiss": { const root = Number(btn.dataset.root); if (!(root > 0)) break;
        state.quizWait.delete(root);
        quizPatch(root, null);  // it goes at once; the history follows
        send("quiz_dismiss", { root }); break; }
      case "quiz-toggle": { const g = state.game; if (!g || !guard("quiz-toggle", 1200)) break;
        const on = !quizOn(g); ask("quiz_set", "game", { on }); g.plan = { ...planOf(g), quiz_on: on };
        renderPlay('[data-act="quiz-toggle"]'); break; }
      case "goal": { const g = state.game, gid = btn.dataset.goal; if (!g || !gid) break;
        const p = planOf(g), mine = Array.isArray(p.goals) ? p.goals.map(String) : [], at = mine.indexOf(gid);
        if (at < 0 && mine.length >= 2) { toast("Two goals at most. Unpick one first."); break; }
        if (!guard(`goal-${gid}`, 500)) break;
        state.goalsPrev = Array.isArray(p.goals) ? p.goals.slice() : [];
        if (at >= 0) mine.splice(at, 1); else mine.push(gid);
        g.plan = { ...p, goals: mine }; ask("goals_set", "game", { goals: mine });
        renderPlay(`[data-act="goal"][data-goal="${CSS.escape(gid)}"]`); break; }
      case "boss-chip": { const B = state.boss, ta = modalBody.querySelector(".qr-boss-reply"); if (!B || !ta || B.result || B.checking) break;
        const t = String(btn.dataset.text || "").trim(); if (!t) break;
        const v = ta.value, s = Number.isInteger(ta.selectionStart) ? ta.selectionStart : v.length;
        const e2 = Number.isInteger(ta.selectionEnd) ? Math.max(s, ta.selectionEnd) : s;
        let before = v.slice(0, s), after = v.slice(e2);
        if (before && !/\s$/.test(before)) before += " ";
        if (after && !/^[\s.,!?;:)]/.test(after)) after = ` ${after}`;
        ta.value = before + t + after;
        const slot = t.indexOf("___"), at = before.length + (slot >= 0 ? slot : t.length);
        ta.focus({ preventScroll: true }); ta.setSelectionRange(at, slot >= 0 ? at + 3 : at);
        // its fixed parts go with the reply as inserted: a phrase is a full attempt at A0/A1
        const parts = t.split("___").map((x) => x.replace(/\s+/g, " ").trim()).filter((x) => /\p{L}/u.test(x));
        B.ins = [...new Set([...(B.ins || []), ...parts])].slice(-20); break; }
      case "quest-bad": { const qid = btn.dataset.qid; if (!qid || state.questWait || !guard(`bad-${qid}`, 3000)) break;
        state.questWait = ask("quest_bad", "quest", { qid });
        const Q = state.game && state.game.quests;  // it goes at once; the fresh panel follows
        if (Q && Array.isArray(Q.active)) Q.active = Q.active.filter((x) => x.id !== qid);
        toast("Thanks for telling us. That quest is gone; a new one is on its way.");
        const inStrip = !!btn.closest(".qr-quest");
        renderGame();
        if (inStrip) { const tog = $(".qr-quest:not([hidden]) .qr-quest-tog"); (tog || input).focus({ preventScroll: true }); }
        else refocus("[data-qhead]");
        clearTimeout(state.questTimer); state.questTimer = setTimeout(() => { if (state.questWait) { state.questWait = 0; renderPlay(); } }, 90000); break; }
      case "boss-dispute": {
        const B = state.boss, qi = Number(btn.dataset.qi);
        if (!B || !B.result || B.disputing != null || !(qi >= 0) || !guard(`bd-${qi}`, 2000)) break;
        B.disputing = qi;
        ask("boss_dispute", "boss_result", { id: B.d.id, qi });
        btn.disabled = true; btn.textContent = "Saving…";
        clearTimeout(B.dtimer); B.dtimer = setTimeout(() => { if (state.boss === B && B.disputing === qi) { B.disputing = null; failToast("No answer came back. Try again."); bossRedraw(); } }, 60000);
        break; }
      case "boss-start": { if (state.bossWait) break; const lang = ["de", "en"].includes(btn.dataset.lang) ? btn.dataset.lang : gameLang();
        state.bossLang = lang; state.bossWait = ask("boss", "boss", { lang }); renderPlay(); }
        clearTimeout(state.bossTimer); state.bossTimer = setTimeout(() => { if (state.bossWait) { state.bossWait = 0; renderPlay(); failToast("No voicemail came back. Try again."); } }, 120000); break;
      case "boss-play": { const B = state.boss; if (!B) break; B.played = true; speak([{ text: String(B.d.text || ""), lang: B.d.lang === "en" ? "en" : "de" }]); break; }
      case "boss-text": { const t = modalBody.querySelector(".qr-boss .qr-boss-text"); if (!t) break; t.hidden = !t.hidden;
        btn.textContent = t.hidden ? "Show text" : "Hide text"; btn.setAttribute("aria-expanded", String(!t.hidden)); break; }
      case "boss-submit": {
        const B = state.boss; if (!B || B.checking || B.result) break;
        const qs = B.d.questions || [];
        const answers = qs.map((q, i) => { const r = modalBody.querySelector(`input[name="qr-bq-${i}"]:checked`); return r ? Number(r.value) : -1; });
        if (answers.some((x) => x < 0)) { B.err = "Pick an answer for each question (a guess is fine)."; bossSync(); break; }
        const ta = modalBody.querySelector(".qr-boss-reply");
        B.reply = ta ? ta.value.trim() : ""; B.err = ""; B.checking = true; B.answers = answers;
        const ins = B.reply ? (B.ins || []).filter((x) => B.reply.includes(x)) : [];  // phrase chips still in the reply
        ask("boss_check", "boss_result", { id: B.d.id, answers, reply: B.reply, ...(ins.length ? { inserted: ins } : {}) });
        clearTimeout(B.timer); B.timer = setTimeout(() => { if (state.boss === B && B.checking) { B.checking = false; B.err = "No answer came back. Try again."; bossSync(); } }, 120000);
        bossSync(); break; }
      case "daily-start": if (state.dailyWait) break; state.dailyWait = ask("daily", "daily"); renderPlay(); break;
      case "daily-close": state.daily = null; renderPlay('[data-act="daily-start"]'); break;
      case "dl-grade": { const D = state.daily; if (!D || !D.cards[D.i] || !guard("dl-grade", 600)) break;
        send("vocab_review", { vid: id, grade: Number(btn.dataset.grade) }); D.graded++; D.i++;
        if (D.i >= D.cards.length) { D.finished = true; ask("daily_done", "daily_done"); }
        renderPlay(D.finished ? '[data-act="daily-close"]' : ".qr-daily-card summary"); break; }
      case "coll-f": state.collF = btn.dataset.r || "all"; state.collN = 120; renderPlay(`[data-act="coll-f"][data-r="${state.collF}"]`); break;
      case "coll-more": state.collN = 2000; renderPlay(".qr-word"); break;
      case "vocab-add": send("vocab_add", { term: btn.dataset.term, translation: btn.dataset.tr, note: btn.dataset.note, example: btn.dataset.ex }); break;
      case "jump-to": send("jump", { chat_id: Number(btn.dataset.chat), mid: id }); closeModal(); break;
      case "wizard-go": {
        const box = el.querySelector(".qr-wizard"), cards = {};
        box.querySelectorAll("select[data-role]").forEach((s) => { if (s.value) cards[s.dataset.role] = Number(s.value); });
        cards.character = [...box.querySelectorAll(".qr-wz-chars input:checked")].map((i) => Number(i.value));
        send("start_story", { cards, title: box.querySelector(".wz-title").value, greeting: Number(box.querySelector(".wz-greet").value || 1) - 1 });
        state.wizard = false; closeModal(); break;
      }
    }
  });
  el.querySelector(".qr-title").addEventListener("dblclick", () => {
    const c = get("chat"); if (!c.id) return;
    const t = prompt("Chat name:", c.title); if (t) send("rename", { chat_id: c.id, title: t });
  });

  // ---------- model events ----------
  const onAux = () => {
    const a = model.get("aux") || {};
    if (!a.kind) return;
    const d = a.data;
    // answers for another chat (the user switched meanwhile) are dropped
    if (a.chat_id != null && a.chat_id !== get("chat").id) return;
    if (["proposals", "threads", "knowledge", "fame", "board"].includes(a.kind) && d && d.chat_id && d.chat_id !== get("chat").id) return;
    // an answer to an older request than the latest of its kind is dropped
    if (a.req != null && Object.prototype.hasOwnProperty.call(state.req, a.kind) && a.req !== state.req[a.kind]) return;
    const failed = !!(d && typeof d === "object" && !Array.isArray(d) && d.error);
    if (a.kind === "trace") {
      state.traceWait = false;
      state.trace = d && typeof d === "object" && !Array.isArray(d) ? d : { error: "No trace came back. Try again." };
      renderTrace();
      return;
    }
    if (a.kind === "signals_dump") {
      state.sigWait = 0;
      const text = failed ? "" : String((d && d.text) || "");
      if (failed) toast(String(d.error), "warn");
      else if (!text) toast("No signals yet.");
      else {
        const n = Number(d.n) || text.split("\n").filter(Boolean).length;
        copyText(text).then((ok) => { if (ok) toast(`Signals copied (${fmtN(n)} lines, JSON).`); else { state.sigText = text; renderSignals(); } });
      }
      renderSignals();
      return;
    }
    if (a.kind === "trace_why") {
      const id = Number(d && d.mid), w = state.why.get(id);
      if (!w) return;
      w.wait = false;
      w.error = failed ? String(d.error) : "";
      w.lines = failed ? null : (Array.isArray(d.lines) ? d.lines.map(String) : []);
      w.requests = failed ? [] : (Array.isArray(d.requests) ? d.requests : []);
      w.n = (w.n || 0) + 1;
      if (w.open) redrawWhy(id);
      return;
    }
    if (a.kind === "fame") { showLate("Fame suggestions", () => fameModal(d.rows || [], true)); return; }
    if (a.kind === "proposals") {
      state.props = d;
      const box = dbody.querySelector(".qr-props");
      if (state.tab === "story" && box) redraw(box, propsHTML, true);
    }
    else if (a.kind === "consist") {
      state.consist = d;
      const box = dbody.querySelector(".qr-consist");
      if (state.tab === "story" && box) redraw(box, consistHTML, true);
    }
    else if (a.kind === "board") {
      state.board = d;
      const box = dbody.querySelector(".qr-board");
      if (state.tab === "story" && box) redraw(box, boardHTML, true);
    }
    else if (a.kind === "threads") {
      state.threads = d;
      const box = dbody.querySelector(".qr-threads");
      if (state.tab === "story" && box) redraw(box, threadsHTML, true);
    }
    else if (a.kind === "knowledge") {
      state.know = d;
      const box = dbody.querySelector(".qr-know");
      if (state.tab === "story" && box) redraw(box, knowHTML, true);
    }
    else if (a.kind === "memory") {
      state.memory = d;
      const f = rootActive();
      const typing = f && dbody.contains(f) && (f.tagName === "TEXTAREA" || (f.tagName === "INPUT" && !f.classList.contains("qr-mem-q")));
      if (state.tab === "memory" && !typing) {
        const q = f && f.classList.contains("qr-mem-q") ? f.value : null, pos = q !== null ? f.selectionStart : 0;
        dbody.innerHTML = tabMemory();
        if (q !== null) { const n = dbody.querySelector(".qr-mem-q"); n.value = q; n.focus(); n.setSelectionRange(pos, pos); }
      }
    }
    else if (a.kind === "vocab") { state.vocab = d; if (state.tab === "learn") keepFocus(renderDrawer); }
    else if (a.kind === "skills") { state.skills = d; if (state.tab === "learn") renderDrawer(); }
    // the challenge panel takes only the answer it waits for (it was not closed or moved on meanwhile)
    else if (a.kind === "challenge") {
      const ch = state.ch;
      if (!ch || !ch.loading) return;
      clearTimeout(ch.timer);
      state.ch = failed ? { error: String(d.error), lang: d.lang || ch.lang } : { q: d || {}, result: null };
      if (state.tab === "learn") { renderDrawer(); const ta = dbody.querySelector(".qr-ch-answer"); if (ta && !drawer.hidden) ta.focus({ preventScroll: true }); }
    }
    else if (a.kind === "challenge_result") {
      const ch = state.ch;
      if (!ch || !ch.q || !ch.checking) return;
      clearTimeout(ch.timer);
      ch.checking = false;
      if (failed) ch.checkErr = String(d.error); else ch.result = d;
      if (state.tab === "learn") renderDrawer();
    }
    else if (a.kind === "session") {
      if (!state.sessWait) return;
      state.sessWait = null;
      if (failed) failToast(String(d.error)); else showLate("5-minute session", () => sessStart(d || {}));
    }
    else if (a.kind === "help_write") {
      const h = state.hw;
      if (!h || !h.loading) return;  // closed meanwhile: it stays closed
      clearTimeout(h.timer);
      state.hw = failed ? { error: String(d.error), input: h.input } : (d || {});
      renderHw();
    }
    else if (a.kind === "switch") {
      if (!state.swWait) return;
      state.swWait = null;
      if (failed) failToast(String(d.error)); else showLate("Switch the subject", () => openModal("Switch the subject", switchHTML(d || {})));
    }
    else if (a.kind === "stt") sttDone(d || {});
    // game mode
    else if (a.kind === "game") {
      if (failed) {
        failToast(String(d.error));
        if (state.game && "en" in d) { if (state.game.en_on === d.en) { state.game.en_on = !d.en; renderGame(); } }  // the English track switch back
        else if (state.game && "quiz_on" in d) {  // the quick question switch back
          const p = planOf(state.game);
          if (p.quiz_on === !!d.quiz_on) { state.game.plan = { ...p, quiz_on: !d.quiz_on }; renderGame(); }
        }
        else if (state.game && "goals" in d) { state.game.plan = { ...planOf(state.game), goals: state.goalsPrev || [] }; renderGame(); }
        else if (state.game && "bandit_on" in d) { state.game.prompts = { ...promptsOf(state.game), on: !d.bandit_on }; renderGame(); }
        else if (state.game && "on" in d && state.game.on === d.on) { state.game.on = !d.on; renderGame(); }
        return;
      }
      if (!d || typeof d !== "object" || (d.chat_id != null && d.chat_id !== get("chat").id)) return;
      state.game = d;
      renderGame();
    }
    else if (a.kind === "game_event") onGameEvent(d || {});
    else if (a.kind === "quality_test") {  // the start or the stop: the test's state, or {error}
      state.qtWait = 0; clearTimeout(state.qtTimer);
      if (failed) { state.qtStop = false; failToast(String(d.error)); renderPlay(); return; }
      if (state.game && d && typeof d === "object") state.game.quality_test = d;
      if (!d || !d.running) state.qtStop = false;
      renderPlay();
    }
    else if (a.kind === "bench") {  // the start or the stop: the bench's state, or {error}
      state.benchWait = 0; clearTimeout(state.benchTimer);
      if (failed) { state.benchStop = false; failToast(String(d.error)); renderPlay(); return; }
      if (state.game && d && typeof d === "object") state.game.bench = d;
      if (!d || !d.running) state.benchStop = false;
      renderPlay();
    }
    else if (a.kind === "bench_result") {  // Copy result: the run as JSON; where copying is not allowed, shown to select
      if (!state.benchCopy) return;
      state.benchCopy = 0;
      if (failed) { failToast(String(d.error)); return; }
      const text = String((d && d.text) || "");
      copyText(text).then((ok) => (ok ? toast("Copied the bench result.") : openModal("Bench result", `<div class="qr-help">Copying is not allowed here. Select the text and press Ctrl+C.</div>
        <textarea class="qr-bench-json" readonly rows="14" aria-label="The bench result as JSON">${esc(text)}</textarea>`)));
    }
    else if (a.kind === "quest_claim") {
      if (!state.claimWait) return;
      state.claimWait = 0; clearTimeout(state.claimTimer);
      if (failed) failToast(String(d.error));
      else if (d && !d.used && d.line) toast(String(d.line), "info", true);  // done: the quest_done celebration says it
      renderGame();
    }
    // the reader: a comprehension quest judged (the celebration says right or the meaning), a reply's quick question,
    // the Me view
    else if (a.kind === "quest_answer") {
      if (!state.pickWait) return;
      const from = state.pickFrom;
      state.pickWait = null; clearTimeout(state.pickTimer);
      if (failed) { failToast(String(d.error)); renderGame(); return; }
      if (state.game && d && d.quests && typeof d.quests === "object" && !Array.isArray(d.quests)) state.game.quests = d.quests;
      renderGame();
      const f = rootActive();
      if (f && f !== document.body && f.isConnected && el.contains(f)) return;
      if (from === "s") { const tog = $(".qr-quest:not([hidden]) .qr-quest-tog"); (tog || input).focus({ preventScroll: true }); }
      else refocus("[data-qhead]");
    }
    else if (a.kind === "quiz") {
      const root = Number(d && d.root);
      if (root) state.quizWait.delete(root);
      if (!state.quizWait.size) clearTimeout(state.quizTimer);
      if (failed) { failToast(String(d.error)); renderHistory(); return; }
      if (!root || !d || typeof d !== "object") return;
      if (d.dismissed) quizPatch(root, null);
      else if ("quiz" in d) quizPatch(root, d.quiz && typeof d.quiz === "object" ? d.quiz : null);
    }
    else if (a.kind === "me") {
      state.meWait = 0; clearTimeout(state.meTimer);
      state.me = failed ? { error: String(d.error) } : d && typeof d === "object" && !Array.isArray(d) ? d : { error: "Nothing came back. Close and open it again." };
      renderPlay();
    }
    else if (a.kind === "quest") {
      if (!state.questWait) return;
      state.questWait = 0; clearTimeout(state.questTimer);
      if (failed) failToast(String(d.error));
      renderPlay();
    }
    else if (a.kind === "rebuild") {
      const R = state.rb;
      if (!R || !R.wait) return;
      R.wait = 0; clearTimeout(state.rbTimer);
      if (failed) { R.err = String(d.error); renderPlay(); return; }
      if (!d || !Array.isArray(d.chunks)) return;
      state.rb = { ...rbNew(d.lang === "de" ? "de" : "en"), d };
      renderPlay('.qr-rb-pool [data-act="rb-put"]');
    }
    else if (a.kind === "rebuild_result") {
      const R = state.rb;
      if (!R || !R.checking || !R.d || (d && d.id && d.id !== R.d.id)) return;
      R.checking = 0; clearTimeout(state.rbTimer);
      if (failed) { R.err = String(d.error); renderPlay(); return; }
      R.result = { ...d, reveal: R.reveal && !d.right }; R.reveal = false;
      renderPlay('[data-act="rb-next"]');
    }
    else if (a.kind === "collection") {
      state.collWait = false;
      state.coll = failed ? { error: String(d.error) } : d;
      renderPlay();
    }
    else if (a.kind === "daily") {
      if (!state.dailyWait) return;
      state.dailyWait = 0;
      if (failed) { failToast(String(d.error)); renderPlay(); return; }
      dailyStart(d || {});
    }
    else if (a.kind === "daily_done") {
      const D = state.daily;
      if (failed) { failToast(String(d.error)); return; }
      if (D && D.finished) D.bonus = !!(d && d.bonus);
      if (state.game && state.game.daily) state.game.daily.done_today = true;
      if (d && d.bonus) cheer("qr-cheer-daily", "Daily five done!", "+0.5 to your level. See you tomorrow.", "check");
      if (d && d.reader && state.game) { state.game.reader = d.reader; if (state.game.readers) state.game.readers[d.reader.lang || state.game.lang] = d.reader; }
      renderPlay();
    }
    else if (a.kind === "boss") {
      if (!state.bossWait) return;
      state.bossWait = 0; clearTimeout(state.bossTimer);
      renderPlay();
      if (failed) { failToast(String(d.error)); return; }
      if (!d || !Array.isArray(d.questions)) return;
      state.boss = { d, result: null, checking: false, err: "", reply: "" };
      showLate("Voicemail", bossShow);
    }
    else if (a.kind === "boss_result") {
      const B = state.boss;
      if (!B || (d && d.id && d.id !== B.d.id)) return;
      if (B.disputing != null) {  // "This answer is right": the boss scored again
        const qi = B.disputing, was = !!(B.result && B.result.passed);
        B.disputing = null; clearTimeout(B.dtimer);
        if (failed) failToast(String(d.error));
        else {
          B.result = { ...B.result, ...d };
          toast(d.passed && !was ? "Counted as right. That makes it a pass!" : "Counted as right. Thanks for telling us.");
        }
        bossRedraw(qi);
        return;
      }
      if (!B.checking) return;
      clearTimeout(B.timer); B.checking = false;
      if (failed) { B.err = String(d.error); if (state.bossOpen && !modal.hidden) bossSync(); else failToast(B.err); return; }
      B.result = d;
      if (state.bossOpen && !modal.hidden) { modalBody.innerHTML = bossHTML(); const f = modalBody.querySelector("[data-focus]"); if (f) f.focus({ preventScroll: true }); }
      else showLate("Boss result", bossShow);
    }
    else if (a.kind === "load") {  // the database upload: begun (its id), failed, or loaded
      const u = state.up, x = d || {};
      if (!u || (x.id && u.id && x.id !== u.id)) return;
      if (failed) { upFail(String(x.error)); return; }
      if (!u.id && x.id) { u.id = x.id; renderXfer(); upNext(); }
      else if (x.done && u.finishing) { state.up = null; renderXfer(); }
    }
    else if (a.kind === "translate") {  // a translation asked for that failed: it can be asked again
      const root = Number((d || {}).root);
      if (!root) return;
      state.trAsked.delete(root);
      state.trFail.set(root, Date.now());
      if (state.trOpen.has(root)) failToast(failed ? String(d.error) : "Couldn't translate this reply. Try again.");
    }
    else if (a.kind === "branches") showLate("Branch tree", () => openModal("Branch tree", (d.map((b) => `<div class="qr-branch ${b.active ? "on" : ""}"><input type="checkbox" class="qr-cmp" value="${b.id}" title="Select to compare">
        <span class="qr-badge">${b.depth} ${b.depth === 1 ? "message" : "messages"}</span><span>${esc(b.preview)}</span>${b.head ? '<span class="qr-muted">active</span>' : `<button class="qr-btn qr-sm" data-act="goto" data-id="${b.id}">Open</button>`}</div>`).join("") || "No branches yet.")
        + (d.length > 1 ? `<button class="qr-btn qr-primary" data-act="compare">${icon("branch")}Compare 2 branches</button>` : "")));
    else if (a.kind === "compare") {
      const col = (msgs, id) => `<div><div class="qr-row"><b>Branch</b><button class="qr-btn qr-sm" data-act="goto" data-id="${id}">Open</button></div>${msgs.map((m) =>
        `<div class="qr-cmp-msg ${m.role}"><span class="qr-muted">${m.role === "user" ? "You" : "Narrator"}</span><div class="qr-md" dir="auto">${md(m.content)}</div></div>`).join("")}</div>`;
      showLate("Compare branches", () => openModal(`Compare branches (split at message ${d.split_at + 1})`, `<div class="qr-cmp-grid">${col(d.a, d.a_id)}${col(d.b, d.b_id)}</div>`));
    }
    else if (a.kind === "note") showLate("System note for this turn", () => openModal("System note for this turn", d.note ? `<pre class="qr-pre">${esc(d.note)}</pre>` : "No note for this turn."));
    else if (a.kind === "side_logs") showLate("Side task log", () => openModal("Side task log", (d || []).map((r) => `<details class="qr-lore"><summary><span class="qr-badge">${esc(r.kind)}</span>
        <span class="qr-muted">${new Date(r.created * 1000).toLocaleString("en-GB")}</span></summary><pre class="qr-pre">${esc(JSON.stringify(r.data, null, 1))}</pre></details>`).join("") || "None yet."));
    else if (a.kind === "variations") showLate(`Variations: ${d.label}`, () => {
      state.variations = d;
      openModal(`Variations: ${d.label}`, (d.options || []).map((o, i) => `<div class="qr-variation"><pre class="qr-pre">${esc(typeof o === "string" ? o : JSON.stringify(o, null, 1))}</pre>
        <button class="qr-btn qr-sm qr-primary" data-act="use-variation" data-i="${i}">Use this</button></div>`).join("") || "The model gave no alternatives. Try again.");
    });
    else if (a.kind === "prompt") showLate("Prompt sent", () => openModal("Prompt sent", `<div class="qr-muted">${fmtN(d.tokens)} tokens (system ${fmtN(d.system_tokens)}) of ${fmtN(d.max)} · epoch ${esc(d.epoch)} · ${esc(d.history_messages)} history messages</div>
        <div class="qr-muted">kwargs ${esc(JSON.stringify(d.kwargs))} · sampler ${esc(JSON.stringify(d.sampling))}</div>
        <h4>System (frozen)</h4><pre class="qr-pre">${esc(d.system)}</pre><h4>Last message + temporary block</h4><pre class="qr-pre">${esc(d.last_user_text)}</pre>`));
    else if (a.kind === "search") showLate("Search results", () => openModal(`Results for "${d.q}"`, (d.results || []).map((r) => `<button class="qr-libitem" data-act="jump-to" data-chat="${Number(r.chat_id)}" data-id="${Number(r.id)}"><b>${esc(r.title)}</b><span>${esc(r.snippet)}</span></button>`).join("") || "Nothing found."));
    else if (a.kind === "wordorder") {
      // asked by the line card: it goes into the card (and the cache); asked with the Word order button: the modal.
      // Failed or skipped (a newer line was asked for): nothing waits for it any more and it can be asked again.
      const w = d || {}, k = normLine(w.text);
      if (failed || w.skipped) {
        state.woAsk.delete(k);
        if (failed) state.woErr.set(k, String(w.error));
        if (state.woModal === k) { state.woModal = null; if (failed) failToast(String(w.error)); }
        if (state.lc && state.lc.text === k) renderCard();
        return;
      }
      if (k) { state.wo.set(k, w); state.woErr.delete(k); }
      const asked = state.woAsk.has(k);
      state.woAsk.delete(k);
      if (state.woModal === k || !asked) { state.woModal = null; showLate("Word order", () => openModal("Word order", woHTML(w))); }
      if (state.lc && state.lc.text === k) renderCard();
    }
    else if (a.kind === "learn") showLate("Explanation", () => openModal("Explanation", `<blockquote>${esc(d.text)}</blockquote><p><b>${esc(d.translation || "")}</b></p>
        <button class="qr-btn qr-sm" data-act="wordorder" data-text="${esc(d.text)}">${icon("learn")}Word order</button>
        ${Array.isArray(d.grammar) && d.grammar.length ? `<ul>${d.grammar.map((g) => `<li>${esc(typeof g === "string" ? g : JSON.stringify(g))}</li>`).join("")}</ul>` : ""}
        ${(Array.isArray(d.vocab) ? d.vocab : []).filter((v) => v && typeof v === "object").map((v) => `<div class="qr-memrow"><b>${esc(v.term)}</b><span>${esc(v.translation)} <span class="qr-muted">${esc(v.note || "")}</span></span>
          <button class="qr-btn qr-sm" data-act="vocab-add" data-term="${esc(v.term)}" data-tr="${esc(v.translation)}" data-note="${esc(v.note || "")}" data-ex="${esc(d.text)}">${icon("plus")}</button></div>`).join("")}`));
    else if (a.kind === "recall") showLate("Recall test", () => openModal("Recall test", d.error ? esc(d.error) : `<p><b>${esc(d.score)}/${esc(d.total)}</b> correct</p>${d.items.map((x) => `<div class="qr-recall ${x.ok ? "ok" : "bad"}">${icon(x.ok ? "check" : "x")}<div><b>${esc(x.q)}</b><br>
        <span class="qr-muted">expected:</span> ${esc(x.expected)}<br><span class="qr-muted">answer:</span> ${esc(x.got)}</div></div>`).join("")}`));
    else if (a.kind === "schema") showLate("Schema", () => openModal(`Schema: ${d.label || d.type}`, `<div class="qr-help">To add a field, add an object to "fields" (key, label, section, type, core, visibility, help, options, columns). No code changes needed.</div>
        <textarea class="qr-schema-text" rows="22">${esc(JSON.stringify(d, null, 2))}</textarea><button class="qr-btn qr-primary" data-act="schema-save">Save schema</button>`));
    else if (a.kind === "scroll_to") setTimeout(() => { const n = list.querySelector(`[data-id="${Number(d)}"]`); if (n) { fol.release(); n.scrollIntoView({ block: "center" }); n.classList.add("flash"); } }, 100);
  };
  function saveBlob(blob, name) {
    const url = URL.createObjectURL(blob);
    const a = Object.assign(document.createElement("a"), { href: url, download: name || "export" });
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }
  const b64Bytes = (b64) => { const s = atob(b64), out = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) out[i] = s.charCodeAt(i); return out; };
  const onExport = () => {
    const ex = model.get("export") || {};
    if (!ex.b64) return;
    saveBlob(new Blob([b64Bytes(ex.b64)], { type: "application/octet-stream" }), ex.name || "export");
  };

  // ---------- database Save and Load, in pieces ----------
  // Load: load_begin answers an id, then one piece of about 1 MB per command, each after the ack of the one before,
  // then load_finish. Save: Python sends a consistent copy through "xfer" one piece at a time and waits for this page's
  // xfer_ack of each; the pieces become one file here. A bar under the buttons shows how far it is.
  const CHUNK = 1024 * 1024;
  function renderXfer() {
    const box = $(".qr-xfer"), u = state.up, d = state.down;
    let text = "", pct = -1;
    if (u) {
      if (!u.id) text = "Loading the database: starting…";
      else if (u.finishing) text = "Loading the database: importing…";
      else { pct = Math.round((u.i / u.n) * 100); text = `Loading the database: ${pct}%`; }
    } else if (d) {
      if (!d.n) text = "Saving the database: making a copy…";
      else { pct = Math.round((d.got / d.n) * 100); text = `Saving the database: ${pct}%`; }
    }
    box.hidden = !text;
    box.querySelector(".qr-xfer-t").textContent = text;
    const bar = box.querySelector(".qr-xfer-bar");
    bar.classList.toggle("busy", pct < 0);
    bar.querySelector("i").style.width = pct < 0 ? "" : `${pct}%`;
    if (pct < 0) bar.removeAttribute("aria-valuenow"); else bar.setAttribute("aria-valuenow", String(pct));
    const sb = el.querySelector('[data-act="save-db"]'), lb = el.querySelector('[data-act="load-db"]');
    if (sb) sb.disabled = !!d;
    if (lb) lb.disabled = !!u;
  }
  function upStart(f) {
    if (state.up) { toast("A database is already being loaded.", "warn"); return; }
    if (!f.size) { toast("That file is empty.", "warn"); return; }
    const n = Math.max(1, Math.ceil(f.size / CHUNK));
    state.up = { file: f, size: f.size, n, i: 0, id: null, seq: 0, finishing: false };
    ask("load_begin", "load", { name: f.name, size: f.size, chunks: n });
    renderXfer();
  }
  async function upNext() {
    const u = state.up;
    if (!u || !u.id || u.seq || u.finishing) return;
    if (u.i >= u.n) { u.finishing = true; ask("load_finish", "load", { id: u.id }); renderXfer(); return; }
    const i = u.i;
    u.seq = -1;  // reading this piece
    let b64;
    try { b64 = await readB64(u.file.slice(i * CHUNK, Math.min(u.size, (i + 1) * CHUNK))); }
    catch (err) { if (state.up === u) upFail(`Could not read the file: ${err}`); return; }
    if (state.up !== u) return;  // given up meanwhile
    u.seq = send("load_chunk", { id: u.id, i, b64 });
  }
  function upFail(text) { state.up = null; renderXfer(); failToast(text); }
  // a piece was taken (its ack; a failure answers before it): the next one goes
  acked.add((s) => { const u = state.up; if (!u || !(u.seq > 0) || s < u.seq) return; u.seq = 0; u.i++; renderXfer(); upNext(); });
  function downStart() {
    if (state.down) return;
    const d = state.down = { id: null, n: 0, got: 0, parts: null, name: "" };
    d.timer = setTimeout(() => { if (state.down === d && !d.n) { state.down = null; renderXfer(); toast("The database copy did not arrive. Try Save again.", "warn"); } }, 120000);
    send("save_db");
    renderXfer();
  }
  // one piece of a database download (only this page's: sid); with the last one the file is put together and saved
  const onXfer = () => {
    const x = model.get("xfer") || {};
    if (!x.id || x.sid !== sid) return;
    const d = state.down;
    if (x.error) {
      if (d) { clearTimeout(d.timer); state.down = null; renderXfer(); }
      failToast(String(x.error)); return;
    }
    if (!Number.isInteger(x.i) || !Number.isInteger(x.n) || x.i < 0 || x.i >= x.n || typeof x.b64 !== "string") return;
    let dd = d;
    if (!dd || dd.id !== x.id) {
      if (x.i !== 0) return;  // a download this page did not see begin
      if (dd) clearTimeout(dd.timer);
      dd = state.down = { id: x.id, n: x.n, got: 0, parts: new Array(x.n), name: String(x.name || "qwen-chat.sqlite") };
    } else if (!dd.n) { clearTimeout(dd.timer); Object.assign(dd, { id: x.id, n: x.n, parts: new Array(x.n), name: String(x.name || "qwen-chat.sqlite") }); }
    if (!dd.parts[x.i]) {
      try { dd.parts[x.i] = b64Bytes(x.b64); } catch (err) { state.down = null; renderXfer(); toast("The database download arrived damaged. Try Save again.", "error"); return; }
      dd.got++;
    }
    send("xfer_ack", { id: x.id, i: x.i });
    renderXfer();
    if (dd.got === dd.n) {
      state.down = null; renderXfer();
      saveBlob(new Blob(dd.parts, { type: "application/octet-stream" }), dd.name);
      toast("Database saved.");
    }
  };
  const onNotice = () => {
    const n = model.get("notice") || {}, box = $(".qr-notice");
    box.hidden = !n.text;
    box.innerHTML = n.text ? `${icon("globe")}<span>${esc(n.text)}</span><button class="qr-icon qr-xs" data-act="notice-close" aria-label="Close">${icon("x")}</button>` : "";
  };
  const onToast = () => {
    const t = model.get("toast") || {};
    if (!t.text) return;
    state.srvToast = Date.now();
    // an edit waiting for its ack: a refusal (busy) or an error keeps the Edit window open
    if (state.editSave && (t.kind === "error" || (t.kind === "warn" && /wait for the reply|click stop/i.test(t.text)))) state.editSave.refused = String(t.text);
    toast(t.text, t.kind || "info", !!t.long);
  };
  // a reply the model drafted for the reader (impersonate): not their own words either
  const onCompose = () => { const c = model.get("compose") || {}; if (c.text) { input.value = c.text; state.ins.set(String(get("chat").id || ""), []); addInserted(c.text); grow(); input.focus(); } };
  const onChat = () => {
    const c = get("chat");
    state.setOv = {};
    const learn = !!((c.settings || {}).learn);
    if (learn !== state.learn) { state.learn = learn; el.classList.toggle("learn", learn); els.clear(); list.innerHTML = ""; }
    el.classList.toggle("trhover", (c.settings || {}).tr_hover !== false);
    if (state.lastChat !== c.id) {
      // the draft stays with its chat: kept for the old one, the new one's put back
      const prev = state.lastChat;
      if (prev) { clearTimeout(draftTimer); saveDraft(prev, input.value); }
      if (prev !== undefined || !input.value) { input.value = loadDraft(c.id); grow(); }
      state.lastChat = c.id; state.studioCard = null; state.imageIntent = false; state.know = null; state.threads = null; state.props = null; state.board = null; els.clear(); list.innerHTML = ""; fol.jump();
      closeCard(); stopRec(true); stopSpeech(); state.playing = null; dropDictation();
      // what was asked in the old chat no longer has a place to go
      if (state.hw) clearTimeout(state.hw.timer);
      if (state.ch) clearTimeout(state.ch.timer);
      state.hw = null; state.ch = null; state.sessWait = null; state.swWait = null; state.woModal = null; state.modalQueue = [];
      // game mode: the panel comes with the chat (the server sends it when the game is on there)
      state.game = null; state.coll = null; state.collWait = false; state.daily = null; state.dailyWait = 0; state.questWait = 0; state.bossWait = 0;
      state.claimWait = 0; clearTimeout(state.claimTimer);
      state.pickWait = null; clearTimeout(state.pickTimer); state.quizWait.clear(); clearTimeout(state.quizTimer);
      state.me = null; state.meWait = 0; clearTimeout(state.meTimer);
      if (prev === undefined) askGame();  // a page (re)loaded: ask, the chat was opened before it was there
      for (const [k, w] of [...state.sttWait]) { clearTimeout(w.timer); state.sttWait.delete(k); w.onState("idle"); }
      renderHw();
    }
    applyLearn(); syncMic(); renderQuest(); renderPhrases();
    syncAvatars(); renderSpeakerBar();
    renderTop(); renderChats(); renderStudio(); renderDrawer(); renderHistory();
  };
  const onCard = () => {
    const card = get("card");
    if (!card.id) return;
    state.cards.set(card.id, card);
    if (state.cardView === "new") state.cardView = card.id;
    const forms = [...el.querySelectorAll(`.qr-card-form[data-card="${card.id}"]`)];
    if (state.formDirty === card.id && forms.some((f) => Number(f.dataset.version) !== card.version)) {
      for (const f of forms) {
        const note = f.querySelector(".qr-stale");
        const html = `${icon("warn")}<span>This card has changed (version ${card.version}). Your unsaved changes are still in this form.</span>
          <button class="qr-btn qr-sm" data-act="card-reload">Load the new version</button>`;
        if (note) note.innerHTML = html; else f.insertAdjacentHTML("afterbegin", `<div class="qr-stale">${html}</div>`);
      }
      return;
    }
    if (card.id === state.studioCard) renderStudio();
    if (state.tab === "cards" && card.id === state.cardView) renderDrawer();
  };
  let raf = 0;
  const onLive = () => { if (!raf) raf = requestAnimationFrame(() => { raf = 0; renderLive(); }); };
  const handlers = {
    "change:chats": renderChats, "change:chat": onChat,
    "change:history": () => { if (!takeHistory()) return; renderHistory(); refreshStory(); if (get("chat").kind === "studio" && state.studioCard) send("card_open", { card_id: state.studioCard }); },
    "change:live": onLive, "change:busy": renderBusy, "change:status": renderStatusLine, "change:queue": renderStatusLine,
    "change:toast": onToast, "change:ctx": renderTop, "change:panels": () => { renderPanels(); renderTop(); renderSpeakerBar(); },
    "change:server": () => {
      renderTop();
      if (state.tab === "learn" && !drawer.hidden) {  // only the Whisper line follows the server
        const k = JSON.stringify(get("server").stt || {}), box = dbody.querySelector(".qr-stt");
        if (k !== state.sttKey) { state.sttKey = k; if (box) box.innerHTML = sttStatusHTML(); }
      }
      if (state.tab !== "model" || drawer.hidden) return;
      const s = get("server");
      const k = JSON.stringify([s.phase, s.preset, s.ctx, s.mtp, s.embed, s.embed_ready, s.rerank_ready, s.rerank_state, s.embed_model, s.error, s.warnings, s.installed]);
      if (k !== state.srvKey) { state.srvKey = k; renderDrawer(); return; }
      const g = dbody.querySelector(".qr-gpu");  // only the GPU line changed: leave the form as it is
      if (g) g.textContent = s.gpu ? `GPU ${s.gpu.util.toFixed(0)}% · VRAM ${s.gpu.used_gb.toFixed(1)} / ${s.gpu.total_gb.toFixed(0)} GB` : "";
    }, "change:backup": renderBackup,
    "change:library": () => { if (state.tab === "cards" || state.tab === "story") renderDrawer(); renderWizard(); },
    "change:card": onCard, "change:story": () => { if (syncAvatars()) renderHistory(); renderSpeakerBar(); renderStudio(); if (state.tab === "story") renderDrawer(); },
    "change:rev": () => {
      if (drawer.hidden) return;
      if (state.tab === "memory") send("memory", { q: (state.memory || {}).q || "" });
      if (state.tab === "story" && state.know) send("knowledge", { holder: state.know.holder });
      if (state.tab === "story" && state.threads) send("threads");
      if (state.tab === "story" && state.board) send("board");
      if (state.tab === "story" && state.props) send("proposals");
    },
    "change:aux": onAux, "change:notice": onNotice, "change:export": onExport, "change:compose": onCompose, "change:boot": renderDrawer,
    "change:beat": onBeat, "change:xfer": onXfer,
  };
  for (const [ev, fn] of Object.entries(handlers)) model.on(ev, fn);
  const timer = setInterval(renderBackup, 30000);
  // some browsers fill the voice list late: a voice that was missing may turn up
  const onVoices = () => state.noVoice.clear();
  const ssv = synth();
  if (ssv && ssv.addEventListener) { try { ssv.getVoices(); ssv.addEventListener("voiceschanged", onVoices); } catch (e) { /* no voices */ } }
  takeHistory();
  onChat(); renderBusy(); renderLive(); renderPanels(); renderBackup(); renderStatusLine(); renderXfer();
  replayKept(); syncConn();
  const cleanup = () => {
    sigFlush(true); clearTimeout(sig.hover);  // the signals not sent yet go now
    for (const [ev, fn] of Object.entries(handlers)) model.off(ev, fn);
    model.off("change:ack", onAck);
    clearInterval(timer); themeObs.disconnect(); ac.abort(); ro1.disconnect(); ro2.disconnect();
    clearTimeout(retryTimer); clearInterval(connTimer); clearTimeout(woTimer); clearTimeout(draftTimer); acked.clear();
    if (state.down) clearTimeout(state.down.timer);
    stopRec(true); stopSpeech(); clearTimeout(lcTimer);
    if (ssv && ssv.removeEventListener) ssv.removeEventListener("voiceschanged", onVoices);
    if (el.__qrCleanup === cleanup) el.__qrCleanup = null;
  };
  el.__qrCleanup = cleanup;
  return cleanup;
}
export default { render };
"""
