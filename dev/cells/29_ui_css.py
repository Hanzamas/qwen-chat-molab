UI_CSS = r"""
.qr { --bg:#212121; --panel:#171717; --raise:#2a2a2a; --bubble:#303030; --line:#363636; --text:#ececec; --muted:#9b9b9b;
  --accent:#2fb886; --accent-ink:#06130d; --danger:#ef5350; --warn:#e0a83a; --ok:#2fb886; --code:#0f0f0f;
  --tr:#a8a8a8; --radius:14px;
  color-scheme: dark; background:var(--bg); color:var(--text); display:flex; position:relative; overflow:hidden;
  height:calc(100vh - 140px); min-height:600px; border:1px solid var(--line); border-radius:18px;
  font: 15px/1.6 ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; }
.qr[data-theme="light"] { --bg:#ffffff; --panel:#f7f7f8; --raise:#ececf1; --bubble:#f1f1f3; --line:#e3e3e8; --text:#1f1f1f;
  --muted:#6b6b72; --accent:#13865f; --accent-ink:#ffffff; --code:#f4f4f6; --tr:#6f6f76; color-scheme: light; }
.qr *, .qr *::before, .qr *::after { box-sizing:border-box; }
.qr .qi { width:18px; height:18px; flex:none; fill:none; stroke:currentColor; stroke-width:2; stroke-linecap:round; stroke-linejoin:round; }
:where(.qr) button { font:inherit; color:inherit; cursor:pointer; }
.qr button:disabled { opacity:.5; cursor:not-allowed; }
.qr :focus-visible { outline:2px solid var(--accent); outline-offset:2px; }
.qr input, .qr textarea, .qr select { font:inherit; color:var(--text); background:var(--raise); border:1px solid var(--line);
  border-radius:10px; padding:7px 10px; width:100%; }
.qr textarea { resize:vertical; line-height:1.5; }
.qr label { display:flex; flex-direction:column; gap:4px; font-size:13px; color:var(--muted); margin:8px 0; }
.qr label.qr-check { flex-direction:row; align-items:center; gap:8px; color:var(--text); }
.qr label.qr-check input { width:auto; }
.qr h4 { margin:18px 0 8px; font-size:13px; text-transform:none; color:var(--text); display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
.qr-muted { color:var(--muted); font-size:13px; }
.qr-pad { padding:10px; }
.qr-row { display:flex; gap:8px; align-items:center; }
.qr-wrap { flex-wrap:wrap; }
.qr-grid2 { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
.qr-btn { display:inline-flex; align-items:center; justify-content:center; gap:6px; background:var(--raise); border:1px solid var(--line);
  border-radius:10px; padding:7px 12px; font-size:14px; white-space:nowrap; }
.qr-btn:hover { border-color:color-mix(in srgb, var(--text) 25%, var(--line)); }
.qr-btn.qr-sm { padding:4px 9px; font-size:13px; border-radius:8px; }
.qr-btn.qr-primary { background:var(--accent); color:var(--accent-ink); border-color:transparent; font-weight:600; }
.qr-btn.qr-danger { color:var(--danger); }
.qr-icon { display:inline-grid; place-items:center; width:34px; height:34px; border-radius:10px; background:transparent; border:0; color:var(--muted); }
.qr-icon:hover { background:var(--raise); color:var(--text); }
.qr-icon.qr-xs { width:26px; height:26px; border-radius:7px; }
.qr-icon.qr-xs .qi { width:15px; height:15px; }
.qr-badge { display:inline-flex; align-items:center; gap:3px; font-size:11px; padding:1px 7px; border-radius:999px; background:var(--raise);
  border:1px solid var(--line); color:var(--muted); font-weight:500; }
.qr-badge .qi { width:11px; height:11px; }

/* sidebar */
.qr-side { width:270px; flex:none; background:var(--panel); border-right:1px solid var(--line); display:flex; flex-direction:column; padding:12px; gap:10px; }
.qr-brand { display:flex; align-items:center; gap:8px; font-weight:650; padding:4px 6px 2px; letter-spacing:-.01em; }
.qr-brand .qi { color:var(--accent); }
.qr-new { display:grid; grid-template-columns:1fr 1fr 1fr; gap:6px; }
.qr-new .qr-btn { padding:7px 6px; font-size:13px; }
.qr-search { flex-direction:row !important; align-items:center; gap:6px !important; background:var(--raise); border:1px solid var(--line);
  border-radius:10px; padding:0 10px; margin:0 !important; color:var(--muted); }
.qr-search input { border:0; background:transparent; padding:8px 0; }
.qr-chats { flex:1; overflow-y:auto; overscroll-behavior:contain; margin:0 -4px; padding:0 4px; }
.qr-group { font-size:12px; color:var(--muted); padding:12px 8px 4px; font-weight:600; }
.qr-chat { display:flex; align-items:center; gap:8px; padding:7px 8px; border-radius:9px; cursor:pointer; color:var(--text); }
.qr-chat .qi { color:var(--muted); width:16px; height:16px; }
.qr-chat:hover { background:var(--raise); }
.qr-chat.on { background:color-mix(in srgb, var(--raise) 70%, var(--text) 8%); }
.qr-chat-t { flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; font-size:14px; }
.qr-chat .qr-icon { visibility:hidden; }
.qr-chat:hover .qr-icon, .qr-chat.on .qr-icon, .qr-chat:focus-within .qr-icon { visibility:visible; }
.qr-chat-open { flex:1; min-width:0; display:flex; align-items:center; gap:8px; background:transparent; border:0; padding:0; text-align:left; }
.qr-side-foot { display:flex; flex-direction:column; gap:8px; border-top:1px solid var(--line); padding-top:10px; }
.qr-side-foot .qr-btn { flex:1; }
.qr-backup { display:flex; align-items:center; gap:6px; font-size:12px; color:var(--muted); }

/* main */
.qr-main { flex:1; min-width:0; display:flex; flex-direction:column; position:relative; }
.qr-top { display:flex; align-items:center; gap:6px; padding:8px 12px; border-bottom:1px solid var(--line); min-height:52px; }
.qr-toggle { display:none; }
.qr-title { font-weight:600; flex:1; min-width:60px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; cursor:text; }
.qr-chips { display:flex; gap:6px; align-items:center; overflow:hidden; }
.qr-chip { display:inline-flex; align-items:center; gap:6px; padding:4px 10px; border-radius:999px; background:var(--raise); border:1px solid var(--line);
  font-size:13px; white-space:nowrap; max-width:260px; overflow:hidden; text-overflow:ellipsis; }
.qr-chip.qr-ghost { background:transparent; color:var(--muted); }
.qr-chip .qi { width:14px; height:14px; }
.qr-dot { width:8px; height:8px; border-radius:50%; display:inline-block; background:var(--muted); flex:none; }
.qr-dot.ok { background:var(--ok); } .qr-dot.bad { background:var(--danger); } .qr-dot.wait { background:var(--warn); animation:qr-pulse 1.4s infinite; }
@keyframes qr-pulse { 50% { opacity:.35; } }
.qr-ctxbar { height:2px; background:transparent; }
.qr-ctxfill { height:100%; width:0; background:var(--accent); transition:width .4s ease; opacity:.7; }
.qr-ctxfill.warn { background:var(--danger); }
.qr-body { flex:1; min-height:0; display:flex; position:relative; }
.qr-scroll { flex:1; overflow-y:auto; overflow-x:hidden; overscroll-behavior:contain; outline:none; }
.qr-col { max-width:800px; margin:0 auto; padding:24px 20px 24px; position:relative; }
.qr-more { display:flex; margin:0 auto 16px; }
.qr-empty { text-align:center; color:var(--muted); margin:16vh auto 0; max-width:520px; }
.qr-empty h2 { color:var(--text); font-weight:600; font-size:24px; margin:0 0 8px; letter-spacing:-.01em; }
.qr-item.flash .qr-msg { animation:qr-flash 1.6s ease; }
@keyframes qr-flash { 0% { background:color-mix(in srgb, var(--accent) 18%, transparent); } 100% { background:transparent; } }
.qr-msg { margin:0 0 26px; }
.qr-user { display:flex; flex-direction:column; align-items:flex-end; gap:6px; }
.qr-bubble { background:var(--bubble); border-radius:20px; padding:10px 16px; max-width:80%; overflow-wrap:anywhere; white-space:normal; }
.qr-user.ooc .qr-bubble, .qr-bot.ooc .qr-md { opacity:.85; font-size:14px; }
.qr-ooc { font-size:11px; font-weight:700; letter-spacing:.04em; color:var(--warn); margin-right:6px; }
.qr-user.pinned .qr-bubble, .qr-bot.pinned .qr-md { box-shadow:inset 3px 0 0 var(--accent); padding-left:12px; }
.qr-atts { display:flex; flex-wrap:wrap; gap:6px; justify-content:flex-end; }
.qr-att { display:inline-flex; align-items:center; gap:5px; font-size:12px; background:var(--raise); border:1px solid var(--line);
  border-radius:8px; padding:2px 8px; max-width:260px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.qr-att.warn { color:var(--warn); }
.qr-att .qi { width:13px; height:13px; }
.qr-actions { display:flex; flex-wrap:wrap; gap:2px; align-items:center; opacity:0; transition:opacity .15s; margin-top:2px; }
.qr-msg:hover .qr-actions, .qr-msg:focus-within .qr-actions { opacity:1; }
@media (hover:none) { .qr-actions { opacity:1; } }
.qr-swipe { display:inline-flex; align-items:center; font-size:12px; color:var(--muted); margin-right:4px; }
.qr-skip-row { display:flex; flex-direction:column; align-items:center; gap:4px; }
.qr-pill { display:inline-flex; align-items:center; gap:6px; font-size:13px; color:var(--muted); border:1px dashed var(--line); border-radius:999px; padding:3px 12px; }
.qr-chapter { display:flex; align-items:center; gap:8px; justify-content:center; color:var(--muted); font-size:13px; margin:8px 0 22px; font-weight:600; }
.qr-chapter::before, .qr-chapter::after { content:""; flex:1; height:1px; background:var(--line); }

/* rendered prose */
.qr-md { overflow-wrap:anywhere; font-size:16px; line-height:1.72; max-width:72ch; }
.qr-md p { margin:0 0 14px; }
.qr-md p:last-child { margin-bottom:0; }
.qr-md h3, .qr-md h4, .qr-md h5, .qr-md h6 { margin:18px 0 8px; line-height:1.3; }
.qr-md ul, .qr-md ol { margin:0 0 14px; padding-left:22px; }
.qr-md blockquote { border-left:3px solid var(--line); margin:10px 0; padding-left:12px; color:var(--muted); }
.qr-md pre { background:var(--code); border:1px solid var(--line); border-radius:10px; padding:12px 14px; overflow-x:auto; font-size:13px; line-height:1.5; }
.qr-md code { font-family:ui-monospace, "SF Mono", Menlo, Consolas, monospace; font-size:.88em; }
.qr-md :not(pre) > code { background:var(--raise); padding:1px 6px; border-radius:6px; }
.qr-md a { color:var(--accent); }
.qr-md table { border-collapse:collapse; margin:10px 0; font-size:14px; display:block; max-width:100%; overflow-x:auto; }
.qr-md th, .qr-md td { border:1px solid var(--line); padding:5px 10px; }
.qr-md p.qr-speaker { display:block; }
.qr-md p.qr-speaker .qr-avatar { display:inline-grid; vertical-align:-6px; margin-right:6px; }
.qr-md .qtr { color:var(--tr); font-style:italic; font-size:.94em; }
.qr.learn .qr-md .qtr { filter:blur(5px); transition:filter .15s; }
.qr.learn .qr-md .qtr:hover { filter:none; }
.qr-para { position:relative; }
.qr-trid { display:none; color:var(--text); font-size:.95em; line-height:1.6; background:var(--panel); border:1px solid var(--line);
  border-radius:10px; padding:8px 12px; }
.qr-para:hover > .qr-trid { display:block; position:absolute; left:0; right:0; top:calc(100% - 6px); z-index:6;
  box-shadow:0 8px 22px rgba(0,0,0,.18); pointer-events:none; }
.qr-para:has(.qq:hover) > .qr-trid { display:none; }
.qr-msg.tr-open .qr-trid { display:block; position:static; box-shadow:none; margin:2px 0 12px; pointer-events:auto; }
.qr.trhover .qr-md .qtr { display:none; }
.qr.trhover .qr-md .qq[data-tr] { position:relative; cursor:help; text-decoration:underline dotted color-mix(in srgb, var(--accent) 55%, transparent);
  text-underline-offset:4px; outline:none; }
.qr.trhover .qr-md .qq[data-tr]:hover::after, .qr.trhover .qr-md .qq[data-tr]:focus::after { content:attr(data-tr); position:absolute;
  left:var(--tipx, 0px); bottom:calc(100% + 6px); width:max-content; max-width:var(--tipw, min(420px, 80vw)); white-space:normal; font-style:normal;
  color:var(--text); background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:6px 10px; z-index:7;
  box-shadow:0 8px 22px rgba(0,0,0,.18); pointer-events:none; }
.wo-h { font-size:12px; color:var(--muted); margin:10px 0 4px; }
.wo-row { display:flex; flex-wrap:wrap; gap:6px; }
.wo-chip { display:inline-flex; flex-direction:column; align-items:center; gap:2px; padding:6px 10px; border-radius:8px; font-size:14px;
  border:1px solid color-mix(in srgb, var(--c, #888780) 45%, transparent); background:color-mix(in srgb, var(--c, #888780) 16%, transparent); }
.wo-chip small { font-size:11px; color:var(--muted); }
.wo-key { flex-direction:row; padding:2px 8px; font-size:12px; }
.wo-legend { margin-top:12px; }
.wo-verb { --c:#E24B4A; } .wo-subject { --c:#378ADD; } .wo-object { --c:#639922; } .wo-place { --c:#BA7517; } .wo-time { --c:#D4537E; }
.wo-negation { --c:#7F77DD; } .wo-connector, .wo-other { --c:#888780; }
.qr.learn .qr-md .qq { cursor:help; text-decoration:underline dotted color-mix(in srgb, var(--accent) 60%, transparent); text-underline-offset:4px; }

/* thinking and tools */
.qr-think { margin-bottom:12px; color:var(--muted); font-size:14px; }
.qr-think summary, .qr-tool summary, .qr-summary summary, .qr-adv summary, .qr-lore summary { cursor:pointer; list-style:none; display:flex; align-items:center; gap:8px; user-select:none; }
.qr-think summary::-webkit-details-marker, .qr-tool summary::-webkit-details-marker { display:none; }
.qr-think-box { max-height:340px; overflow-y:auto; overscroll-behavior:contain; border-left:2px solid var(--line); margin:8px 0 6px; padding:2px 0 2px 14px; }
.qr-think.full .qr-think-box { max-height:none; }
.qr-think-body { white-space:pre-wrap; font-size:13.5px; line-height:1.6; }
.qr-think-follow, .qr-think-full { margin:0 6px 0 16px; }
.qr-tools { display:flex; flex-direction:column; gap:4px; margin-bottom:10px; }
.qr-tool { font-size:13px; color:var(--muted); }
.qr-tool summary b { color:var(--text); font-family:ui-monospace, Menlo, Consolas, monospace; font-weight:500; font-size:12.5px; }
.qr-tool summary span { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; max-width:420px; }
.qr-tool summary em { color:var(--warn); font-style:normal; }
.qr-tool.err > summary em { color:var(--danger); }
.qr-toolset > .qr-tools { margin:6px 0 0 20px; }
.qr-fame-row { display:flex; flex-wrap:wrap; gap:6px 8px; align-items:center; padding:6px 0; border-bottom:1px solid var(--line); }
.qr-fame-row b { min-width:140px; }
.qr-fame-row .fm-for { flex:1; min-width:160px; }
.qr-fame-row .qr-fame-why { flex-basis:100%; font-size:12px; }
.qr-toolset > summary b { font-family:inherit; }
.qr-tool pre { white-space:pre-wrap; background:var(--code); border:1px solid var(--line); border-radius:8px; padding:8px 10px; max-height:260px; overflow:auto; font-size:12px; }
.qr-dices, .qr-flags { display:flex; flex-wrap:wrap; gap:6px; margin:6px 0 10px; align-items:center; }
.qr-dice { display:inline-flex; align-items:center; gap:6px; font-size:12.5px; border-radius:999px; padding:2px 10px; border:1px solid var(--line); }
.qr-dice.ok { color:var(--ok); } .qr-dice.bad { color:var(--danger); }
.qr-dice .qi, .qr-flag .qi { width:14px; height:14px; }
.qr-flag { display:inline-flex; align-items:center; gap:6px; font-size:12.5px; color:var(--warn); }
.qr-fact { display:flex; gap:8px; font-size:13px; border:1px solid color-mix(in srgb, var(--warn) 45%, var(--line)); border-radius:10px; padding:8px 10px; margin:8px 0; }
.qr-fact .qi { color:var(--warn); }
.qr-partial { display:flex; align-items:center; gap:8px; color:var(--warn); font-size:13px; margin-top:8px; }
.qr-error { color:var(--danger); font-size:13.5px; margin-top:8px; white-space:pre-wrap; }
.qr-stats-line { color:var(--muted); font-size:12px; margin-top:10px; }
.qr-phase { margin-top:6px; font-size:13px; }
.qr-typing { display:inline-flex; gap:4px; padding:6px 0; }
.qr-typing span { width:6px; height:6px; border-radius:50%; background:var(--muted); animation:qr-blink 1.2s infinite; }
.qr-typing span:nth-child(2) { animation-delay:.2s; } .qr-typing span:nth-child(3) { animation-delay:.4s; }
@keyframes qr-blink { 0%, 80%, 100% { opacity:.25; } 40% { opacity:1; } }
@media (prefers-reduced-motion: reduce) { .qr-typing span, .qr-dot.wait { animation:none; } }
.qr-summary { border:1px dashed var(--line); border-radius:12px; padding:8px 12px; color:var(--muted); font-size:13px; }
.qr-summary .qr-md { font-size:14px; color:var(--text); margin-top:8px; }

/* choices */
.qr-choices { display:flex; flex-direction:column; gap:14px; margin-top:16px; }
.qr-q { font-size:14.5px; color:var(--muted); margin-bottom:8px; line-height:1.55; }
.qr-opt { display:flex; align-items:stretch; gap:4px; margin-bottom:6px; }
.qr-opt-main { flex:1; text-align:left; background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:10px 14px;
  line-height:1.55; font-size:14.5px; }
.qr-opt-main:hover { border-color:var(--accent); }

/* game panels */
.qr-status-panel { border-bottom:1px solid var(--line); padding:8px 16px; font-size:13px; display:flex; flex-direction:column; gap:6px; }
.qr-sp-head { display:flex; align-items:center; gap:6px; flex-wrap:wrap; }
.qr-sp-head .qi { width:14px; height:14px; color:var(--muted); }
.qr-stats { display:flex; flex-wrap:wrap; gap:4px 18px; }
.qr-stat { display:flex; align-items:center; gap:6px; }
.qr-stat span { color:var(--muted); }
.qr-sbar { width:70px; height:5px; background:var(--raise); border-radius:999px; overflow:hidden; }
.qr-sbar i { display:block; height:100%; background:var(--accent); }
.qr-stat em { font-style:normal; font-size:11.5px; } .qr-stat em.up { color:var(--ok); } .qr-stat em.dn { color:var(--danger); }
.qr-tags { display:flex; flex-wrap:wrap; gap:6px; }
.qr-tag { font-size:12px; color:var(--muted); background:var(--raise); border-radius:8px; padding:1px 8px; }
.qr-world { border-top:1px solid var(--line); max-height:34vh; overflow-y:auto; }
.qr-world-head { display:flex; align-items:center; gap:8px; width:100%; background:transparent; border:0; padding:8px 16px; font-size:13px; text-align:left; }
.qr-world-head .qr-muted { flex:1; }
.qr-world-body { padding:0 16px 10px; font-size:13.5px; }
.qr-event { padding:3px 0; } .qr-event.new { color:var(--text); font-weight:500; }
.qr-skips { display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin-top:8px; color:var(--muted); }

.qr-npcs { font-size:12.5px; color:var(--muted); }
.qr-npcs summary { cursor:pointer; list-style:none; display:flex; align-items:center; gap:6px; }
.qr-npc { display:flex; flex-wrap:wrap; gap:4px 6px; align-items:center; padding:3px 0; color:var(--text); }
.qr-notice { max-width:800px; margin:0 auto 6px; display:flex; align-items:flex-start; gap:8px; font-size:13.5px; background:var(--panel);
  border:1px solid var(--line); border-radius:12px; padding:8px 10px; }
.qr-notice span { flex:1; }
.qr-conn { max-width:800px; margin:0 auto 6px; display:flex; align-items:flex-start; gap:8px; font-size:13px; color:var(--warn);
  border:1px solid color-mix(in srgb, var(--warn) 45%, var(--line)); border-radius:12px; padding:7px 10px; background:var(--panel); }
.qr-conn .qi { width:15px; height:15px; margin-top:2px; }
.qr-conn span { flex:1; }
.qr-conn .qr-btn { flex:none; align-self:center; }
.qr-conn.quiet { color:var(--muted); border-color:var(--line); align-items:center; }
.qr-conn-dot { flex:none !important; width:8px; height:8px; border-radius:50%; background:var(--warn); animation:qr-pulse 1.4s infinite; }
.qr-xfer { display:flex; flex-direction:column; gap:5px; font-size:12px; color:var(--muted); }
.qr-xfer-bar { height:5px; border-radius:999px; background:var(--raise); overflow:hidden; }
.qr-xfer-bar i { display:block; height:100%; width:0; background:var(--accent); transition:width .3s ease; }
.qr-xfer-bar.busy i { width:35%; animation:qr-slide 1.3s ease-in-out infinite; }
@keyframes qr-slide { 0% { transform:translateX(-100%); } 100% { transform:translateX(290%); } }
@media (prefers-reduced-motion: reduce) { .qr-conn-dot, .qr-xfer-bar.busy i { animation:none; } }
.qr-speaker-bar { display:flex; flex-wrap:wrap; align-items:center; gap:6px; max-width:800px; margin:0 auto 6px; font-size:13px; }
.qr-speaker-bar .qr-chip { display:inline-flex; align-items:center; gap:6px; }
.qr-speaker-bar .qr-chip.on { outline:1px solid var(--text); }
.qr-spk-list { display:contents; }
.qr-spk-list.all { display:flex; flex-wrap:wrap; gap:6px; flex-basis:100%; max-height:28vh; overflow:auto; padding:2px 0; }
.qr-spk-q { width:170px; }
.qr-stale { display:flex; align-items:center; gap:8px; font-size:13px; color:var(--warn); background:var(--panel);
  border:1px solid var(--line); border-radius:10px; padding:8px 10px; margin-bottom:10px; }
.qr-stale span { flex:1; }
.qr-cmp-grid { display:grid; grid-template-columns:1fr 1fr; gap:14px; }
.qr-cmp-msg { border-top:1px solid var(--line); padding:8px 0; }
.qr-cmp-msg.user .qr-md { color:var(--muted); }
.qr-cmp-msg .qr-md { font-size:14px; }
.qr-variation { border:1px solid var(--line); border-radius:12px; padding:8px 10px; margin-bottom:10px; }
.qr-var { margin-bottom:8px; }
.qr-var select { flex:1; }
.qr-branch input { width:auto; }
@media (max-width: 760px) { .qr-cmp-grid { grid-template-columns:1fr; } }

/* composer */
.qr-composer { padding:8px 20px 16px; }
.qr-pending, .qr-statusline { max-width:800px; margin:0 auto 6px; display:flex; flex-wrap:wrap; gap:6px; font-size:13px; color:var(--muted); }
.qr-form { max-width:800px; margin:0 auto; display:flex; align-items:flex-end; gap:4px; background:var(--bubble); border:1px solid var(--line);
  border-radius:26px; padding:6px 6px 6px 8px; }
.qr-form:focus-within { border-color:color-mix(in srgb, var(--text) 30%, var(--line)); }
.qr .qr-input:focus-visible { outline:none; }
.qr-input { flex:1; border:0 !important; background:transparent !important; resize:none !important; padding:8px 4px !important; max-height:240px; }
.qr-note-chip { font-size:12px; border:1px solid var(--line); background:var(--raise); border-radius:999px; padding:4px 10px; color:var(--muted);
  max-width:180px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; align-self:center; }
.qr-send { width:36px; height:36px; border-radius:50%; border:0; background:var(--text); color:var(--bg); display:grid; place-items:center; flex:none; }
.qr-send.stop { background:var(--danger); color:#fff; }
.qr-jump { position:absolute; left:50%; transform:translateX(-50%); bottom:14px; width:36px; height:36px; border-radius:50%;
  background:var(--panel); border:1px solid var(--line); display:grid; place-items:center; color:var(--text); z-index:3; box-shadow:0 2px 10px rgba(0,0,0,.25); }
.qr-drop { position:absolute; inset:12px; border:2px dashed var(--accent); border-radius:16px; background:color-mix(in srgb, var(--accent) 8%, transparent);
  display:flex; align-items:center; justify-content:center; font-size:16px; pointer-events:none; z-index:5; }
.qr-drop[hidden], .qr [hidden] { display:none !important; }

/* studio pane */
.qr-studio { width:400px; flex:none; border-left:1px solid var(--line); overflow-y:auto; overscroll-behavior:contain; padding:12px 14px; background:var(--panel); }
.qr-studio-head { display:flex; align-items:center; justify-content:space-between; margin-bottom:8px; }
.qr-studio-quick, .qr-studio-tabs { display:flex; flex-wrap:wrap; gap:6px; margin-bottom:10px; }
.qr-tabbtn { display:inline-flex; align-items:center; gap:6px; background:transparent; border:1px solid transparent; border-radius:9px; padding:5px 9px; font-size:13px; color:var(--muted); }
.qr-tabbtn.on { background:var(--raise); border-color:var(--line); color:var(--text); }
.qr-tabbtn .qi { width:15px; height:15px; }

/* drawer */
.qr-drawer { position:absolute; top:0; right:0; bottom:0; width:min(460px, 100%); background:var(--panel); border-left:1px solid var(--line);
  display:flex; flex-direction:column; z-index:6; box-shadow:-8px 0 24px rgba(0,0,0,.25); }
.qr-drawer-head { display:flex; align-items:center; gap:6px; padding:8px 10px; border-bottom:1px solid var(--line); }
.qr-tabs { display:grid; grid-template-columns:repeat(7, minmax(0, 1fr)); gap:2px; flex:1; }
.qr-tabs .qr-tabbtn { flex-direction:column; gap:2px; font-size:11.5px; padding:5px 2px; }
.qr-drawer-body { flex:1; overflow-y:auto; overscroll-behavior:contain; padding:4px 16px 24px; }
.qr-drawer-body section { border-bottom:1px solid var(--line); padding-bottom:12px; }
.qr-slider { flex-direction:row !important; align-items:center; gap:10px !important; }
.qr-slider input { flex:1; padding:0; background:transparent; border:0; accent-color:var(--accent); }
.qr-slider output { width:44px; text-align:right; color:var(--text); font-variant-numeric:tabular-nums; }
.qr-adv { margin-top:14px; font-size:13px; color:var(--muted); }
.qr-linkrow, .qr-memrow, .qr-branch, .qr-factrow { display:flex; align-items:center; gap:8px; padding:6px 0; border-bottom:1px solid color-mix(in srgb, var(--line) 60%, transparent); font-size:13.5px; }
.qr-linkrow b, .qr-memrow span:not(.qr-badge):not(.qr-muted), .qr-branch span:not(.qr-badge):not(.qr-muted) { flex:1; min-width:0; overflow-wrap:anywhere; }
.qr-memrow.undone { opacity:.5; }
.qr-libitem { display:flex; align-items:center; gap:8px; width:100%; text-align:left; background:transparent; border:0; border-radius:9px; padding:7px 8px; font-size:14px; flex-wrap:wrap; }
.qr-libitem:hover { background:var(--raise); }
.qr-libitem span:nth-of-type(1) { flex:1; }
.qr-canon { display:flex; flex-direction:column; gap:6px; margin-bottom:10px; }
.qr-srv { display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
.qr-help { font-size:12px; color:var(--muted); margin:2px 0 6px; }
.qr-flash { border:1px solid var(--line); border-radius:12px; padding:14px; }
.qr-flash-term { font-size:22px; font-weight:600; margin-bottom:8px; }
.qr-recall { display:flex; gap:8px; margin:8px 0; font-size:13.5px; }
.qr-recall.ok .qi { color:var(--ok); } .qr-recall.bad .qi { color:var(--danger); }

/* card form */
.qr-card-form fieldset { border:1px solid var(--line); border-radius:12px; padding:6px 12px 10px; margin:12px 0; }
.qr-card-form legend { font-size:12.5px; color:var(--muted); padding:0 6px; font-weight:600; }
.qr-card-top { display:flex; align-items:center; gap:12px; margin:10px 0; }
.qr-avatar { width:56px; height:56px; border-radius:12px; object-fit:cover; background:var(--raise); display:grid; place-items:center; color:var(--muted); }
.qr-avatar.sm { width:26px; height:26px; border-radius:7px; }
.qr .qr-flabel { font-size:13px; color:var(--text); font-weight:500; display:flex; flex-direction:row; gap:6px; align-items:center;
  flex-wrap:wrap; margin:0 0 4px; }
.qr-field { margin:10px 0; }
.qr-field label { margin:0 0 4px; }
.qr-table { display:flex; flex-direction:column; gap:4px; }
.qr-trow { display:flex; gap:4px; align-items:center; }
.qr-trow input { padding:5px 8px; font-size:13px; }
.qr-thead span { flex:1; font-size:11.5px; color:var(--muted); }
.qr-thead span:last-child { flex:none; width:26px; }
.qr-lore { border-bottom:1px solid color-mix(in srgb, var(--line) 60%, transparent); padding:6px 0; font-size:13.5px; }
.qr-lore-edit { display:flex; flex-direction:column; gap:6px; margin:8px 0; }
.qr-tl { display:grid; grid-template-columns:150px 1fr 1fr 26px 26px; gap:4px; margin:4px 0; }
.qr-tl input { padding:5px 8px; font-size:13px; }
.qr-version-sel { width:auto; }

/* modal and toasts */
.qr-modal { position:absolute; inset:0; background:rgba(0,0,0,.45); display:grid; place-items:center; z-index:8; padding:16px; }
.qr-modal-box { background:var(--panel); border:1px solid var(--line); border-radius:16px; width:min(760px, 100%); max-height:88%; display:flex; flex-direction:column; }
.qr-modal-head { display:flex; align-items:center; justify-content:space-between; padding:10px 14px; border-bottom:1px solid var(--line); font-weight:600; }
.qr-modal-body { overflow-y:auto; padding:12px 16px 18px; font-size:14px; }
.qr-pre { white-space:pre-wrap; background:var(--code); border:1px solid var(--line); border-radius:10px; padding:10px; font-size:12px; max-height:40vh; overflow:auto; }
.qr-wizard select, .qr-wizard input { margin-top:2px; }
.qr-wz-chars { display:flex; flex-wrap:wrap; gap:4px 16px; margin:4px 0 8px; }
.qr-toasts { position:absolute; left:50%; transform:translateX(-50%); bottom:96px; display:flex; flex-direction:column; gap:6px; z-index:9; width:min(560px, 92%); }
.qr-toast { background:var(--text); color:var(--bg); border-radius:12px; padding:9px 14px; font-size:13.5px; white-space:pre-wrap; box-shadow:0 4px 16px rgba(0,0,0,.3); cursor:pointer; }
.qr-toast.qr-error { background:var(--danger); color:#fff; } .qr-toast.qr-warn { background:var(--warn); color:#1a1200; }

/* learning: listening, line card, nouns, cloze, hard words */
.qr { --g-m:#6ea8ff; --g-f:#ff7d7d; --g-n:#5fd08a; }
.qr[data-theme="light"] { --g-m:#1b5fc4; --g-f:#c42f2f; --g-n:#14793a; }
.qr .g-m { color:var(--g-m); } .qr .g-f { color:var(--g-f); } .qr .g-n { color:var(--g-n); }
.qr .wo-chip.g-m { box-shadow:inset 0 -2px 0 var(--g-m); } .qr .wo-chip.g-f { box-shadow:inset 0 -2px 0 var(--g-f); } .qr .wo-chip.g-n { box-shadow:inset 0 -2px 0 var(--g-n); }
.qr-say { display:inline-grid; place-items:center; width:24px; height:24px; vertical-align:-6px; margin:0 1px 0 3px; padding:0; border:0;
  border-radius:6px; background:transparent; color:var(--muted); opacity:.7; }
.qr-say .qi { width:15px; height:15px; }
.qr-say:hover, .qr-say:focus-visible { opacity:1; color:var(--text); background:var(--raise); }
.qr-say-p { opacity:0; }
.qr-para:hover .qr-say-p, .qr-say-p:focus-visible { opacity:.75; }
.qr-say-id { display:none; }
.qr-msg.tr-open .qr-say-id { display:inline-grid; }
@media (hover:none) { .qr-say-p { opacity:.55; } }
.qr-md .qq.speaking { background:color-mix(in srgb, var(--accent) 20%, transparent); border-radius:4px; }
.qr-para.reading { background:color-mix(in srgb, var(--accent) 7%, transparent); border-radius:8px; }
.qr-drama.on { color:var(--accent); background:var(--raise); }
.qr.lf .qr-md .qq:not(.heard), .qr.lf .qr-md .qtr.lf-hide { filter:blur(5px); cursor:pointer; transition:filter .15s; }
.qr.lf.trhover .qr-md .qq[data-tr]:not(.heard):is(:hover, :focus)::after,
.qr.lcard.trhover .qr-md .qq[data-tr]:is(:hover, :focus)::after { display:none; }
.qr.lcard .qr-md .qq { cursor:pointer; }
.qr-md .qq.lc-on { background:color-mix(in srgb, var(--accent) 12%, transparent); border-radius:4px; }
.qr-hard { text-decoration:underline dashed color-mix(in srgb, var(--warn) 75%, transparent); text-underline-offset:4px; cursor:help;
  position:relative; outline:none; }
.qr-hard:focus-visible { outline:2px solid var(--accent); outline-offset:2px; border-radius:3px; }
.qr-hard:is(:hover, :focus, .on)::after { content:attr(data-mean); position:absolute; left:var(--tipx, 0px); bottom:calc(100% + 6px);
  width:max-content; max-width:var(--tipw, min(320px, 80vw)); white-space:normal; font-style:normal; font-weight:400; font-size:14px;
  line-height:1.45; color:var(--text); background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:5px 9px;
  z-index:7; box-shadow:0 8px 22px rgba(0,0,0,.18); pointer-events:none; }
.qr-md input.cz { display:inline-block; padding:0 4px; margin:0 1px; font:inherit; font-size:.95em; line-height:1.3; height:1.6em;
  border-radius:6px; border:1px dashed var(--accent); background:var(--raise); vertical-align:baseline; filter:none; }
.qr-md input.cz:focus { border-style:solid; outline:none; box-shadow:0 0 0 2px color-mix(in srgb, var(--accent) 35%, transparent); }
.cz-ans { border-radius:4px; padding:0 3px; font-weight:600; }
.cz-ans.ok { color:var(--ok); background:color-mix(in srgb, var(--ok) 14%, transparent); }
.cz-ans.bad { color:var(--danger); background:color-mix(in srgb, var(--danger) 12%, transparent); }
.cz-ans s { color:var(--muted); font-weight:400; margin-right:4px; }
.qr-lc { position:absolute; z-index:7; background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:10px 12px 12px;
  box-shadow:0 10px 28px rgba(0,0,0,.3); font-size:14px; line-height:1.5; }
.qr-lc-head { display:flex; gap:6px; align-items:flex-start; }
.qr-lc-de { flex:1; min-width:0; font-weight:600; font-size:15px; overflow-wrap:anywhere; padding-top:2px; }
.qr-lc-mean { display:flex; gap:8px; align-items:baseline; margin-top:4px; overflow-wrap:anywhere; }
.qr-lc-mean > span:last-child { min-width:0; }
.qr-lc-tag { flex:none; font-size:10.5px; font-weight:700; letter-spacing:.04em; color:var(--muted); border:1px solid var(--line);
  border-radius:5px; padding:0 4px; line-height:1.6; }
.qr-lc-nouns { margin-top:6px; font-size:13px; }
.qr-lc-wo { margin-top:8px; }
.qr-lc .wo-chip { padding:3px 7px; font-size:13px; }
.qr-lc-btns { display:flex; flex-wrap:wrap; gap:5px; margin-top:10px; }
.qr-lc-btns .qr-btn.qr-sm { padding:4px 8px; gap:5px; }
.qr-lc-btns .qr-btn .qi, .qr-hw .qr-btn .qi, .qr-shadow .qr-btn .qi, .qr-modal-body .qr-btn.qr-sm .qi { width:15px; height:15px; }
.qr-linkbtn { background:none; border:0; padding:0; margin-top:4px; color:var(--accent); font-size:12.5px; text-decoration:underline; text-underline-offset:3px; }

/* learning: writing help, corrections, dictation */
.qr-hw { max-width:800px; margin:0 auto 6px; background:var(--panel); border:1px solid var(--line); border-radius:14px; padding:8px 12px 10px;
  max-height:42vh; overflow-y:auto; overscroll-behavior:contain; font-size:14px; }
.qr-hw-head { display:flex; align-items:center; gap:8px; }
.qr-hw-head b { display:inline-flex; align-items:center; gap:6px; flex:1; }
.qr-hw-head b .qi { width:16px; height:16px; color:var(--accent); }
.qr-hw-action { display:flex; gap:8px; align-items:baseline; margin:6px 0; font-size:13.5px; overflow-wrap:anywhere; }
.qr-hw-opt { border-top:1px solid var(--line); padding:8px 0 6px; }
.qr-hw-top { display:flex; align-items:center; gap:8px; }
.qr-hw-line { font-size:15px; font-weight:500; margin:4px 0 2px; overflow-wrap:anywhere; }
.qr-hw-mean { display:flex; gap:8px; align-items:baseline; color:var(--muted); font-size:13px; overflow-wrap:anywhere; margin-top:2px; }
.qr-hw-opt .qr-row { margin-top:6px; flex-wrap:wrap; }
.qr-form .qr-icon.rec { color:#fff; background:var(--danger); animation:qr-pulse 1.4s infinite; }
.qr-form .qr-icon.wait { color:var(--warn); }
.qr-corr { max-width:80%; align-self:flex-end; font-size:13.5px; background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:6px 10px; }
.qr-corr.fix { border-color:color-mix(in srgb, var(--warn) 45%, var(--line)); }
.qr-corr summary { cursor:pointer; list-style:none; display:flex; gap:6px; align-items:flex-start; }
.qr-corr summary::-webkit-details-marker { display:none; }
.qr-corr summary .qi { width:15px; height:15px; margin-top:3px; flex:none; color:var(--warn); }
.qr-corr.ok summary { color:var(--muted); }
.qr-corr.ok summary .qi { color:var(--ok); }
.qr-corr-diff { overflow-wrap:anywhere; }
.qr-corr-body { padding:2px 0 2px 21px; }
.qr del.df-del { color:var(--danger); text-decoration:line-through; }
.qr ins.df-add { color:var(--ok); text-decoration:underline; text-underline-offset:3px; font-weight:600; }
.qr-corr-row { display:flex; gap:8px; align-items:baseline; margin-top:6px; overflow-wrap:anywhere; }
.qr-corr-row > span:last-child { min-width:0; }
.qr-corr-k { flex:none; width:82px; font-size:12px; color:var(--muted); }
.qr-corr-why { margin:6px 0 4px; padding-left:18px; color:var(--muted); }
.qr-corr .qr-btn { margin-top:6px; }
.qr-corr-err { display:flex; align-items:center; gap:6px; color:var(--muted); border-color:color-mix(in srgb, var(--danger) 40%, var(--line)); }
.qr-corr-err .qi { width:15px; height:15px; color:var(--danger); }
.qr-corr-err .qr-linkbtn { margin-top:0; }
.qr-edit-busy { margin:6px 0 10px; }
/* while a reply is written: buttons the server refuses look disabled (a click says why) */
.qr.busy .qr-list :is([data-act="edit"], [data-act="reroll"], [data-act="swipe"], [data-act="delete"], [data-act="branch"], [data-act="continue"]) { opacity:.4; cursor:not-allowed; }

/* learning: shadowing, switch the subject, Learn tab, session */
.qr-shadow { border:1px solid var(--line); border-radius:12px; padding:10px 12px; margin:10px 0; }
.qr-sh-line { font-size:16px; font-weight:600; margin-bottom:4px; overflow-wrap:anywhere; }
.qr-shadow .qr-row { margin-top:8px; }
.qr-sh-status { margin-top:6px; min-height:1em; }
.qr-shadow.rec .qr-sh-go { background:var(--danger); color:#fff; }
.qr-score { display:flex; align-items:baseline; gap:2px; margin:8px 0 4px; }
.qr-score b { font-size:28px; line-height:1; font-variant-numeric:tabular-nums; }
.qr-score.ok b { color:var(--ok); } .qr-score.mid b { color:var(--warn); } .qr-score.low b { color:var(--danger); }
.qr-sh-words { font-size:15px; line-height:1.8; overflow-wrap:anywhere; }
.qr .sh-same { color:var(--ok); }
.qr .sh-miss { color:var(--danger); text-decoration:underline 2px; text-underline-offset:3px; font-weight:600; }
.qr .sh-extra { color:var(--warn); text-decoration:line-through; font-style:italic; }
.qr-sw-orig { font-weight:600; margin:4px 0 6px; overflow-wrap:anywhere; }
.qr-sw-row { display:flex; gap:10px; align-items:flex-start; padding:8px 0; border-top:1px solid var(--line); }
.qr-sw-row .wo-key { min-width:46px; justify-content:center; flex:none; }
.qr-sw-body { flex:1; min-width:0; }
.qr-sw-de { font-size:15px; overflow-wrap:anywhere; }
.qr-sw-de .wo-t { background:color-mix(in srgb, var(--c, #888780) 22%, transparent); border-radius:4px; padding:0 2px; }
.qr-sw-de b.sw-ch { font-weight:700; text-decoration:underline; text-underline-offset:3px; }
.qr-deck-kinds { display:flex; flex-wrap:wrap; gap:6px; margin-bottom:10px; }
.qr-deck-kinds .qr-chip .qr-muted { font-size:12px; }
.qr-deck-kinds .qr-chip.on { border-color:var(--accent); background:color-mix(in srgb, var(--accent) 16%, var(--raise)); }
.qr-deckrow { display:flex; align-items:center; gap:8px; padding:6px 0; border-bottom:1px solid color-mix(in srgb, var(--line) 60%, transparent); font-size:13.5px; }
.qr-deck-txt { flex:1; min-width:0; display:flex; flex-direction:column; overflow-wrap:anywhere; line-height:1.45; }
.qr-flash-kind { font-size:11.5px; color:var(--muted); font-weight:600; letter-spacing:.03em; margin-bottom:2px; }
.qr-flash.sentence .qr-flash-term, .qr-flash.mistake .qr-flash-term { font-size:17px; line-height:1.45; }
.qr-flash-term { overflow-wrap:anywhere; }
.qr-flash .qr-row { margin-top:8px; }
.qr-skillset { margin:6px 0 12px; }
.qr-skill-head { display:flex; align-items:center; gap:8px; margin-bottom:4px; }
.qr-skill { display:grid; grid-template-columns:84px 1fr 32px; gap:8px; align-items:center; font-size:13px; padding:2px 0; }
.qr-skill .qr-sbar { width:auto; height:7px; }
.qr-skill b { text-align:right; font-variant-numeric:tabular-nums; font-weight:500; }
.qr-ch { border:1px solid var(--line); border-radius:12px; padding:10px 12px; margin-top:10px; font-size:14px; }
.qr-ch-prompt { font-size:16px; font-weight:600; margin:2px 0 8px; overflow-wrap:anywhere; }
.qr-ch .qr-row { margin-top:8px; }
.qr-stt { display:flex; flex-wrap:wrap; gap:8px; align-items:center; font-size:13px; margin:6px 0; }
.qr-stt-note { display:flex; gap:6px; align-items:flex-start; }
.qr-stt-note .qi { width:14px; height:14px; margin-top:1px; }
.qr-sess-prog { display:flex; align-items:center; gap:10px; margin-bottom:10px; }
.qr-sess-prog .qr-sbar { flex:1; width:auto; height:6px; }
.qr-sess-line { font-size:18px; font-weight:600; margin:8px 0; overflow-wrap:anywhere; }
.qr-sess-line.veil { filter:blur(7px); user-select:none; }
@media (prefers-reduced-motion: reduce) { .qr-form .qr-icon.rec { animation:none; } }

/* game mode: quest strip, phrase bar, celebrations, the Play section, the boss */
.qr { --r-common:#9b9b9b; --r-uncommon:#5fd08a; --r-rare:#6ea8ff; --r-epic:#c79bff; --gold:#e8b949; }
.qr[data-theme="light"] { --r-common:#6b6b72; --r-uncommon:#14793a; --r-rare:#1b5fc4; --r-epic:#7a3fc2; --gold:#9a6a00; }
.qr-sr { position:absolute; width:1px; height:1px; padding:0; margin:-1px; overflow:hidden; clip:rect(0 0 0 0); white-space:nowrap; border:0; }
.qr-composer { position:relative; }
.qr-quest { max-width:800px; margin:0 auto 6px; background:var(--panel); border:1px solid color-mix(in srgb, var(--accent) 35%, var(--line));
  border-radius:12px; padding:5px 8px 7px 10px; font-size:13.5px; }
.qr-quest.min { padding-bottom:5px; }
.qr-quest-head { display:flex; align-items:center; gap:6px; min-width:0; }
.qr-quest-head > .qi { width:15px; height:15px; color:var(--accent); }
.qr-quest-head b { flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.qr-quest-k { font-size:11.5px; font-weight:600; color:var(--accent); }
.qr-quest-tog .qi { transition:transform .15s ease; transform:rotate(180deg); }
.qr-quest.min .qr-quest-tog .qi { transform:none; }
.qr-quest-row { padding-left:21px; }
.qr-quest-row + .qr-quest-row { border-top:1px solid var(--line); margin-top:5px; padding-top:5px; }
.qr-quest-goal, .qr-gquest-goal { color:var(--muted); overflow-wrap:anywhere; }
.qr-quest-t2 { display:block; }
.qr-quest-hints { display:flex; flex-wrap:wrap; gap:5px; margin-top:5px; }
.qr-quest-acts { display:flex; justify-content:flex-end; align-items:center; gap:10px; margin-top:4px; }
.qr-quest-claim { margin-top:0; padding:4px 2px; min-height:28px; flex:none; }
.qr-quest-claim[aria-disabled="true"] { opacity:.6; text-decoration:none; cursor:default; }
.qr-gdone-row small.qr-gdone-fix { color:var(--text); }
.qr-gq-miss { align-items:center; gap:8px; margin:4px 0 8px; }
.qr-quest-acts .qr-btn.qr-sm { padding:2px 8px; font-size:12px; }
.qr-gquest-top .qr-btn { flex:none; }
.qr-gquality { margin:10px 0; font-size:13px; }
.qr-gquality > summary { display:flex; align-items:baseline; gap:8px; padding:4px 0; cursor:pointer; flex-wrap:wrap; }
.qr-gquality > summary .qr-muted { margin-left:auto; text-align:right; min-width:0; overflow-wrap:anywhere; }
.qr-gquality > summary::-webkit-details-marker { display:none; }
.qr-gq-list { margin:4px 0 8px; padding-left:18px; }
.qr-gq-list li { padding:2px 0; overflow-wrap:anywhere; }
.qr-whybtn { display:inline-flex; align-items:center; gap:3px; height:26px; padding:0 7px; border-radius:7px; border:0; background:transparent; color:var(--muted); font-size:12px; }
.qr-whybtn .qi { width:14px; height:14px; }
.qr-whybtn:hover, .qr-whybtn.on { background:var(--raise); color:var(--text); }
.qr-why { margin-top:6px; padding:8px 10px; border:1px solid var(--line); border-radius:10px; background:var(--raise); font-size:13px; max-width:100%; min-width:0; }
.qr-why-h { display:flex; align-items:center; justify-content:space-between; gap:8px; margin-bottom:4px; }
.qr-why-list { margin:2px 0 4px; padding-left:18px; }
.qr-why-list li { padding:1px 0; overflow-wrap:anywhere; }
.qr-why-raw summary { cursor:pointer; color:var(--muted); font-size:12px; }
.qr-why-raw pre, .qr-trace pre { white-space:pre-wrap; overflow-wrap:anywhere; overflow:auto; max-height:260px; font-size:11.5px; margin:4px 0 0; }
.qr-trace { font-size:13px; }
.qr-tr-bar { gap:6px; margin:6px 0; }
.qr-tr-kind { display:inline-flex; align-items:center; gap:6px; }
.qr-tr-kind select { max-width:180px; }
.qr-tr-sum, .qr-tr-reqs { margin:4px 0 8px; padding-left:18px; }
.qr-tr-sum li, .qr-tr-reqs li { padding:2px 0; overflow-wrap:anywhere; }
.qr-tr-reqs li.bad { color:var(--danger); }
.qr-tr-reqs .qr-error { display:inline; margin:0; font-size:inherit; }
.qr-tr-turn { margin:2px 0; }
.qr-tr-turn > summary { cursor:pointer; list-style:none; display:flex; align-items:center; gap:6px; padding:3px 0; overflow-wrap:anywhere; }
.qr-tr-turn > summary::-webkit-details-marker { display:none; }
.qr-tr-caught { color:var(--warn); }
.qr-sigs { margin-top:14px; font-size:13px; }
.qr-sig-n { margin:4px 0; overflow-wrap:anywhere; }
.qr-sig-text { display:flex; flex-direction:column; gap:4px; margin-top:6px; color:var(--muted); font-size:12.5px; }
.qr-sig-text textarea { width:100%; box-sizing:border-box; font-size:11.5px; font-family:var(--mono, monospace); }
.qr-qt { margin-top:10px; padding-top:8px; border-top:1px solid var(--line); }
.qr-qt-ctl { gap:8px; align-items:center; margin:6px 0; }
.qr-qt-prog { font-weight:600; }
.qr-qt-t { width:100%; border-collapse:collapse; margin:8px 0; table-layout:fixed; }
.qr-qt-t caption { text-align:left; font-weight:600; padding:2px 0; }
.qr-qt-t th, .qr-qt-t td { text-align:left; vertical-align:top; padding:3px 6px 3px 0; border-bottom:1px solid color-mix(in srgb, var(--line) 60%, transparent); overflow-wrap:anywhere; }
.qr-qt-t th { width:34%; font-weight:normal; color:var(--muted); }
.qr-qt-s { margin:6px 0; }
.qr-qt-s > summary { cursor:pointer; padding:4px 0; }
.qr-qt-sb { padding:8px 0; border-bottom:1px solid color-mix(in srgb, var(--line) 60%, transparent); overflow-wrap:anywhere; }
.qr-qt-st { margin:4px 0; padding:6px 8px; background:var(--raise); border-radius:8px; }
.qr-qt-tr, .qr-boss-trl { margin:4px 0; color:var(--muted); overflow-wrap:anywhere; }
.qr-qt-k { font-size:12px; font-weight:600; color:var(--text); margin-right:4px; }
.qr-qt-q { margin:4px 0; padding-left:18px; }
.qr-qt-q ul { margin:2px 0 4px; padding-left:16px; }
.qr-qt-q li.ok b { color:var(--ok); }
.qr-bench-l { display:inline-flex; align-items:center; gap:6px; }
.qr-bench-l select { max-width:100%; min-width:0; }
.qr-bench-pick { gap:10px; margin:6px 0; }
.qr-bench-t th[scope="col"] { font-weight:600; color:var(--text); overflow-wrap:anywhere; }
.qr-bench-t th[scope="col"] ~ th { width:auto; }
.qr-bench-t td.better { color:var(--ok); } .qr-bench-t td.worse { color:var(--danger); }
.qr-bench-m { font-size:11.5px; font-weight:600; }
.qr-bench-v { margin:2px 0 6px; overflow-wrap:anywhere; }
.qr-bench-json { width:100%; box-sizing:border-box; font:12px/1.4 ui-monospace, monospace; }
.qr-phrases { max-width:800px; margin:0 auto 6px; display:flex; gap:6px; align-items:center; overflow-x:auto; overscroll-behavior-x:contain;
  scrollbar-width:thin; padding-bottom:2px; }
.qr-phr-k { display:inline-flex; align-items:center; gap:4px; flex:none; font-size:12px; color:var(--muted); }
.qr-phr-k .qi { width:13px; height:13px; color:var(--accent); }
.qr-phrase { display:inline-flex; align-items:center; gap:4px; flex:none; font-size:13px; padding:3px 10px; border-radius:999px; white-space:nowrap;
  background:color-mix(in srgb, var(--accent) 10%, var(--raise)); border:1px solid color-mix(in srgb, var(--accent) 35%, var(--line)); color:var(--text); }
.qr-phrase:hover { border-color:var(--accent); }
.qr-phrase.done { background:var(--raise); border-color:var(--line); }
.qr-phrase .qi { width:12px; height:12px; color:var(--ok); }
.qr-xp { position:absolute; right:28px; bottom:58px; font-size:13px; font-weight:700; color:var(--accent); pointer-events:none;
  font-variant-numeric:tabular-nums; animation:qr-xp 1.8s ease-out forwards; }
@keyframes qr-xp { 0% { opacity:0; transform:translateY(6px); } 15% { opacity:1; } 100% { opacity:0; transform:translateY(-22px); } }
.qr-cheers { position:absolute; top:62px; left:50%; transform:translateX(-50%); display:flex; flex-direction:column; align-items:center; gap:6px;
  z-index:7; width:min(420px, 92%); pointer-events:none; }
.qr-cheer { pointer-events:auto; display:flex; align-items:center; gap:10px; background:var(--panel); color:var(--text); border:1px solid var(--line);
  border-left:3px solid var(--accent); border-radius:12px; padding:7px 12px; font-size:13.5px; box-shadow:0 6px 20px rgba(0,0,0,.3); cursor:pointer;
  max-width:100%; animation:qr-cheer-in .25s ease-out; }
.qr-cheer-i { display:grid; place-items:center; width:28px; height:28px; border-radius:50%; flex:none; color:var(--accent);
  background:color-mix(in srgb, var(--accent) 14%, transparent); }
.qr-cheer-t { display:flex; flex-direction:column; min-width:0; }
.qr-cheer-t b, .qr-cheer-t small { overflow-wrap:anywhere; }
.qr-cheer-t small { color:var(--muted); font-size:12.5px; }
.qr-cheer.big { padding:10px 16px; font-size:15px; border-left-color:var(--gold); animation:qr-cheer-big .6s cubic-bezier(.2,1.4,.4,1); }
.qr-cheer.big .qr-cheer-i { width:36px; height:36px; color:var(--gold); background:color-mix(in srgb, var(--gold) 16%, transparent); }
.qr-cheer.big .qr-cheer-i .qi { width:22px; height:22px; }
.qr-cheer-badge, .qr-cheer-boss, .qr-cheer-star { border-left-color:var(--gold); }
.qr-cheer-star .qr-cheer-i { color:var(--gold); background:color-mix(in srgb, var(--gold) 16%, transparent); }
.qr-cheer-star .qr-cheer-i .qi { fill:var(--gold); }
.qr-cheer-badge .qr-cheer-i, .qr-cheer-boss .qr-cheer-i { color:var(--gold); background:color-mix(in srgb, var(--gold) 16%, transparent); }
.qr-cheer-word.r-rare { border-left-color:var(--r-rare); } .qr-cheer-word.r-rare .qr-cheer-i { color:var(--r-rare); }
.qr-cheer-word.r-epic { border-left-color:var(--r-epic); } .qr-cheer-word.r-epic .qr-cheer-i { color:var(--r-epic); }
@keyframes qr-cheer-in { from { opacity:0; transform:translateY(-6px); } to { opacity:1; transform:none; } }
@keyframes qr-cheer-big { 0% { opacity:0; transform:scale(.7); } 60% { opacity:1; transform:scale(1.06); } 100% { transform:scale(1); } }
@media (prefers-reduced-motion: reduce) { .qr-cheer, .qr-cheer.big, .qr-xp, .qr-quest-tog .qi, .qr-sum-i { animation:none; transition:none; } }
.qr-lc-game { display:flex; flex-wrap:wrap; align-items:center; gap:6px; margin-top:8px; padding-top:8px; border-top:1px solid var(--line); }
.qr-lc-game .qr-chip { font-size:12.5px; padding:3px 9px; }
.qr-play h4 { justify-content:flex-start; }
.qr-play h4 > .qi { width:16px; height:16px; color:var(--accent); }
.qr-play-sw { margin-left:auto; }
.qr-switch { min-width:52px; font-size:12px; font-weight:600; padding:3px 10px; border-radius:999px; border:1px solid var(--line); background:var(--raise); color:var(--muted); }
.qr-switch[aria-checked="true"] { background:var(--accent); color:var(--accent-ink); border-color:transparent; }
.qr-gcard { border:1px solid var(--line); border-radius:12px; padding:10px 12px; margin:8px 0; font-size:14px; }
.qr-gcard .qr-row { margin-top:8px; }
.qr-gsec { margin:10px 0; font-size:14px; }
.qr-gsec-h { display:flex; align-items:center; gap:6px; margin-bottom:4px; }
.qr-gsec-h .qi { width:16px; height:16px; color:var(--accent); }
.qr-gsec-h .qr-muted { margin-left:auto; }
.qr-reader-top { display:flex; align-items:center; gap:10px; }
.qr-band { display:grid; place-items:center; width:44px; height:44px; border-radius:12px; font-weight:700; font-size:16px; flex:none;
  background:color-mix(in srgb, var(--accent) 16%, var(--raise)); color:var(--text); border:1px solid color-mix(in srgb, var(--accent) 45%, var(--line)); }
.qr-reader-name { display:flex; flex-direction:column; min-width:0; }
.qr-reader-bar, .qr-boss-bar { width:auto; height:7px; margin-top:8px; }
.qr-readers { display:grid; grid-template-columns:repeat(auto-fit, minmax(190px, 1fr)); gap:8px; margin:8px 0; }
.qr-readers .qr-gcard { margin:0; min-width:0; display:flex; flex-direction:column; }
.qr-reader-name b { overflow-wrap:anywhere; }
.qr-reader-name b .qr-muted { font-weight:500; }
.qr-reader.full { border-color:color-mix(in srgb, var(--gold) 55%, var(--line)); }
.qr-reader.full .qr-reader-bar i { background:var(--gold); }
.qr-stars { display:flex; gap:2px; margin-top:8px; }
.qr-star .qi { width:16px; height:16px; color:color-mix(in srgb, var(--muted) 55%, transparent); }
.qr-star.on .qi { color:var(--gold); fill:var(--gold); }
.qr-reader .qr-gboss { margin-top:8px; padding-top:8px; border-top:1px solid color-mix(in srgb, var(--line) 70%, transparent); }
.qr-gboss-l { display:flex; align-items:flex-start; gap:6px; flex-wrap:wrap; font-size:13.5px; }
.qr-gboss-l > .qi { width:15px; height:15px; color:var(--accent); margin-top:3px; flex:none; }
.qr-gboss-l > span:not(.qr-badge) { flex:1; min-width:0; overflow-wrap:anywhere; }
.qr-reader .qr-reader-ctl { margin-top:8px; }
.qr-reader .qr-help { margin-top:6px; }
.qr-lang-b { margin-right:4px; vertical-align:1px; }
.qr-qlang { flex:none; font-size:10px; font-weight:700; letter-spacing:.02em; padding:0 6px; margin-right:2px; }
.qr-quest-t2 .qr-qlang { margin-right:4px; vertical-align:1px; }
.qr-qex { margin-top:4px; font-size:13px; }
.qr-qex summary { cursor:pointer; color:var(--muted); }
.qr-qex-t { padding:4px 0 2px; font-style:italic; overflow-wrap:anywhere; }
.qr-en-row { display:flex; align-items:center; gap:10px; margin:6px 0 2px; font-size:13.5px; }
.qr-en-l { display:flex; flex-direction:column; flex:1; min-width:0; }
.qr-en-row .qr-switch { flex:none; }
.qr-rb-langs { margin-top:4px; }
.qr-rb-langs .qr-chip.on { border-color:var(--accent); background:color-mix(in srgb, var(--accent) 16%, var(--raise)); }
.qr-rb-line, .qr-rb-pool { display:flex; flex-wrap:wrap; gap:6px; margin-top:8px; min-width:0; }
.qr-rb-line { min-height:38px; padding:6px; border-radius:10px; border:1px dashed var(--line); align-items:center; }
.qr-rb-line.ok { border-style:solid; border-color:var(--ok); }
.qr-rb-line.miss { border-style:solid; border-color:color-mix(in srgb, var(--gold) 60%, var(--line)); }
.qr-rb-piece { font-size:14px; padding:6px 12px; max-width:100%; overflow-wrap:anywhere; white-space:normal; text-align:left; cursor:pointer; }
.qr-rb-res { display:flex; flex-wrap:wrap; align-items:baseline; gap:6px; margin-top:8px; font-size:13.5px; }
.qr-rb-res > span { overflow-wrap:anywhere; min-width:0; }
.qr-rb-ok { color:var(--ok); display:inline-flex; align-items:center; gap:4px; }
.qr-rb-ok .qi { width:14px; height:14px; }
.qr-reader-ctl label.qr-inline { flex-direction:row; align-items:center; gap:6px; margin:0; color:var(--text); }
.qr-reader-ctl select { width:auto; padding:4px 8px; }
.qr-gquest { border:1px solid var(--line); border-radius:10px; padding:8px 10px; margin:6px 0; }
.qr-gquest-top { display:flex; align-items:center; gap:6px; }
.qr-gquest-top .qi { width:15px; height:15px; color:var(--accent); flex:none; }
.qr-gquest-top b { flex:1; min-width:0; overflow-wrap:anywhere; }
.qr-gdone { margin-top:6px; font-size:13px; }
.qr-gdone summary, .qr-gcoll summary, .qr-gbadges summary { cursor:pointer; }
.qr-gdone-row { display:flex; gap:6px; align-items:flex-start; padding:3px 0; }
.qr-gdone-row .qi { width:14px; height:14px; color:var(--ok); margin-top:3px; flex:none; }
.qr-gdone-row small { display:block; color:var(--muted); }
.qr-ready { color:var(--accent); border-color:color-mix(in srgb, var(--accent) 50%, var(--line)); }
.qr-gdaily .qr-muted .qi { width:14px; height:14px; color:var(--ok); vertical-align:-2px; }
.qr-daily-card { margin-top:4px; }
.qr-gcoll, .qr-gbadges { margin:10px 0; }
.qr-gcoll > summary, .qr-gbadges > summary { display:flex; align-items:baseline; gap:8px; padding:4px 0; }
.qr-gcoll > summary .qr-muted, .qr-gbadges > summary .qr-muted { margin-left:auto; }
.qr-gcoll > summary::-webkit-details-marker, .qr-gbadges > summary::-webkit-details-marker { display:none; }
.qr-sum-i { width:14px !important; height:14px !important; align-self:center; color:var(--muted); transition:transform .15s ease; }
.qr details[open] > summary > .qr-sum-i { transform:rotate(90deg); }
.qr-boss-msg:focus { outline:none; }
.qr-rdot { width:8px; height:8px; border-radius:50%; display:inline-block; background:var(--rc, var(--muted)); }
.qr .r-common { --rc:var(--r-common); } .qr .r-uncommon { --rc:var(--r-uncommon); } .qr .r-rare { --rc:var(--r-rare); }
.qr .r-epic { --rc:var(--r-epic); } .qr .r-unknown { --rc:var(--line); }
.qr-words { display:grid; grid-template-columns:repeat(auto-fill, minmax(118px, 1fr)); gap:6px; margin-top:6px; }
.qr-word { position:relative; display:flex; flex-direction:column; padding:6px 8px; border-radius:9px; border:1px solid var(--line);
  border-left:3px solid var(--rc, var(--line)); background:color-mix(in srgb, var(--rc, var(--raise)) 7%, var(--panel)); min-width:0; }
.qr-word b { font-weight:600; overflow-wrap:break-word; hyphens:auto; }
.qr-word small { color:var(--muted); font-size:12px; overflow-wrap:anywhere; }
.qr-word-m { position:absolute; top:4px; right:5px; color:var(--ok); }
.qr-word-m .qi { width:12px; height:12px; }
.qr-badges { display:grid; grid-template-columns:repeat(auto-fill, minmax(150px, 1fr)); gap:6px; margin-top:6px; }
.qr-bdg { display:flex; gap:8px; align-items:flex-start; padding:7px 8px; border:1px solid var(--line); border-radius:10px; font-size:13px; }
.qr-bdg-i { display:grid; place-items:center; width:26px; height:26px; border-radius:50%; flex:none; background:var(--raise); color:var(--muted); }
.qr-bdg-i .qi { width:15px; height:15px; }
.qr-bdg-t { display:flex; flex-direction:column; min-width:0; }
.qr-bdg-t small { color:var(--muted); font-size:12px; }
.qr-bdg.got { border-color:color-mix(in srgb, var(--gold) 45%, var(--line)); }
.qr-bdg.got .qr-bdg-i { color:var(--gold); background:color-mix(in srgb, var(--gold) 16%, transparent); }
.qr-bdg.locked .qr-bdg-t b { color:var(--muted); font-weight:500; }
.qr-boss .qr-row, .qr-boss-res .qr-row { margin-top:10px; flex-wrap:wrap; }
.qr-boss-text { font-size:16px; font-weight:500; margin:10px 0 4px; padding:8px 10px; background:var(--raise); border-radius:10px; overflow-wrap:anywhere; }
.qr-bq { border:1px solid var(--line); border-radius:10px; padding:6px 12px 4px; margin:10px 0 0; }
.qr-bq legend { padding:0 4px; font-weight:600; font-size:14px; overflow-wrap:anywhere; }
.qr-bq label.qr-check { margin:4px 0; align-items:flex-start; }
.qr-bq label.qr-check input { margin-top:4px; }
.qr-boss-rl { margin-top:12px !important; color:var(--text) !important; }
.qr-boss-err { min-height:1.2em; margin-top:4px; }
.qr-boss-msg { margin:4px 0; }
.qr-boss-band { display:flex; align-items:center; gap:6px; margin:4px 0 8px; }
.qr-boss-band .qi { color:var(--gold); }
.qr-bres { margin:6px 0 10px; padding-left:0; list-style:none; }
.qr-bres li { display:flex; gap:8px; align-items:flex-start; padding:5px 0; border-bottom:1px solid color-mix(in srgb, var(--line) 60%, transparent); }
.qr-bres li .qi { width:16px; height:16px; margin-top:3px; flex:none; color:var(--muted); }
.qr-bres li.ok .qi { color:var(--ok); }
.qr-bres li > span { display:flex; flex-direction:column; min-width:0; overflow-wrap:anywhere; }
.qr-bres small { color:var(--muted); font-size:12.5px; }
.qr-bres .qr-bdispute { align-self:flex-start; margin-top:4px; }
.qr-boss-fix { max-width:none; align-self:auto; margin:6px 0; }
.qr-boss-tr { margin:8px 0; font-size:13.5px; }
.qr-boss-tr summary { cursor:pointer; }
.qr-boss-ex { margin:6px 0 0; }
.qr-boss-hit { margin:4px 0; }
/* the reader: quest reasons and forms, comprehension quests, the quick question, goals, the Me view, tiredness */
.qr-quest-why { font-size:13px; color:var(--muted); margin-top:3px; overflow-wrap:anywhere; }
.qr-quest-why-k { color:var(--text); font-weight:600; }
.qr-quest-form { font-size:13px; margin-top:3px; color:var(--text); overflow-wrap:anywhere; }
.qr-pick { margin-top:6px; }
.qr-pick-line { font-weight:600; padding:2px 0 4px; overflow-wrap:anywhere; }
.qr-pick-l { align-items:center; gap:8px; }
.qr-pick-show summary { cursor:pointer; color:var(--muted); font-size:13px; }
.qr-pick-opts { display:flex; flex-wrap:wrap; gap:6px; margin-top:4px; }
.qr-pick-o, .qr-quiz-o { white-space:normal; text-align:left; max-width:100%; overflow-wrap:anywhere; }
.qr-pick-o[aria-disabled="true"], .qr-quiz-o[aria-disabled="true"] { cursor:default; }
.qr-quiz { border:1px solid var(--line); border-radius:10px; padding:8px 10px; margin:8px 0 4px; font-size:14px; max-width:100%; box-sizing:border-box; }
.qr-quiz-h { display:flex; align-items:center; gap:6px; }
.qr-quiz-h > .qi { width:15px; height:15px; color:var(--accent); flex:none; }
.qr-quiz-h .qr-icon { margin-left:auto; }
.qr-quiz-q { margin:6px 0; overflow-wrap:anywhere; }
.qr-quiz-opts { display:flex; flex-wrap:wrap; gap:6px; }
.qr-quiz-o.ok { border-color:var(--ok); background:color-mix(in srgb, var(--ok) 16%, var(--raise)); }
.qr-quiz-o.miss { border-color:var(--warn); }
.qr-quiz-res { margin-top:6px; overflow-wrap:anywhere; }
.qr-quiz-res .qi { width:15px; height:15px; color:var(--ok); vertical-align:-2px; margin-right:4px; }
.qr-quiz-quote { margin-top:4px; font-style:italic; }
.qr-goals { border:1px solid var(--line); border-radius:12px; padding:8px 12px; margin:8px 0; font-size:14px; min-width:0; }
.qr-goals legend { padding:0 4px; font-weight:600; }
.qr-goals .qr-chip.on { border-color:var(--accent); background:color-mix(in srgb, var(--accent) 16%, var(--raise)); }
.qr-goals .qr-chip[aria-disabled="true"] { opacity:.6; }
.qr-gme { margin:10px 0; font-size:14px; }
.qr-gme > summary { cursor:pointer; display:flex; align-items:baseline; gap:8px; padding:4px 0; list-style:none; }
.qr-gme > summary .qr-muted { margin-left:auto; }
.qr-gme > summary::-webkit-details-marker { display:none; }
.qr-me-lang { border:1px solid var(--line); border-radius:10px; padding:8px 10px; margin:6px 0; }
.qr-me-h { display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
.qr-me-role { font-size:13px; color:var(--muted); margin-top:2px; }
.qr-me-n { margin-top:4px; }
.qr-me-l { margin-top:4px; }
.qr-me-k { font-weight:600; font-size:13px; }
.qr-me-l ul { margin:2px 0 0; padding-left:18px; }
.qr-me-l li { overflow-wrap:anywhere; }
.qr-tired { display:flex; align-items:center; gap:6px; margin-top:6px; font-size:13px; color:var(--muted); }
.qr-tired .qi { width:14px; height:14px; flex:none; }
.qr-boss-chips { margin:6px 0; }
.qr-boss-chips .qr-row { gap:5px; margin-top:4px; }
@media (max-width: 760px) {
  .qr-cheers { top:56px; }
  .qr-xp { right:16px; bottom:52px; }
  .qr-words { grid-template-columns:repeat(auto-fill, minmax(100px, 1fr)); }
  .qr-badges { grid-template-columns:1fr 1fr; }
}

/* narrow screens */
@media (max-width: 900px) { .qr.studio-on .qr-studio { position:absolute; inset:52px 0 0 auto; width:min(400px, 92%); z-index:4; box-shadow:-6px 0 18px rgba(0,0,0,.25); } }
@media (max-width: 760px) {
  .qr { height:calc(100vh - 80px); border-radius:12px; }
  .qr-side { position:absolute; z-index:7; inset:0 auto 0 0; transform:translateX(-102%); transition:transform .2s ease; box-shadow:6px 0 18px rgba(0,0,0,.3); }
  .qr.side-open .qr-side { transform:none; }
  .qr-toggle { display:inline-grid; }
  .qr-chips .qr-ghost { display:none; }
  .qr-col { padding:16px 12px; }
  .qr-composer { padding:6px 10px 10px; }
  .qr-bubble, .qr-corr { max-width:92%; }
  .qr-form .qr-icon { width:30px; }
  .qr-corr-k { width:70px; }
  .qr-grid2 { grid-template-columns:1fr; }
  .qr-tl { grid-template-columns:1fr 1fr; }
}
"""

UI_ESM = UI_PURIFY_JS + UI_BASE_JS + UI_APP_JS
