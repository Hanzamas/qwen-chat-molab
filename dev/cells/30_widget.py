import anywidget as _aw
import traitlets as _tl


class ChatWidget(_aw.AnyWidget):
    _esm = UI_ESM
    _css = UI_CSS
    boot = _tl.Dict({}).tag(sync=True)
    chats = _tl.List([]).tag(sync=True)
    chat = _tl.Dict({}).tag(sync=True)
    history = _tl.Dict({"items": [], "total": 0}).tag(sync=True)
    live = _tl.Dict({}).tag(sync=True)
    busy = _tl.Bool(False).tag(sync=True)
    status = _tl.Unicode("").tag(sync=True)
    toast = _tl.Dict({}).tag(sync=True)
    ctx = _tl.Dict({"used": 0, "max": 0}).tag(sync=True)
    panels = _tl.Dict({}).tag(sync=True)
    server = _tl.Dict({}).tag(sync=True)
    backup = _tl.Dict({}).tag(sync=True)
    library = _tl.Dict({}).tag(sync=True)
    card = _tl.Dict({}).tag(sync=True)
    story = _tl.Dict({}).tag(sync=True)
    aux = _tl.Dict({}).tag(sync=True)
    command = _tl.Dict({}).tag(sync=True)
    ack = _tl.Dict({}).tag(sync=True)  # {sid, seq}: the last command of that page that ran
    export = _tl.Dict({}).tag(sync=True)
    compose = _tl.Dict({}).tag(sync=True)
    queue = _tl.Int(0).tag(sync=True)
    notice = _tl.Dict({}).tag(sync=True)
    rev = _tl.Int(0).tag(sync=True)  # bumped when data shown on request (memory list) may have changed


class ChatApp:
    """Bridges the widget and the Engine: commands from the browser in, state out."""

    def __init__(self):
        self.w = ChatWidget()
        self.engine = Engine(emit=self.on_event)
        self.tr = Translator(self.engine)
        self.learner = Learner(self.engine, self.tr)
        self.limit = EngineView.DISPLAY_LIMIT
        self._live_t = 0.0
        self._cards_lock = threading.Lock()
        self._cards_timer = None
        self._cards_ids = set()
        self.dead = False
        self._req = None  # the page's request id of the command running now (see _run_command)
        # Views of the open chat are made outside this lock and put on screen inside it, only while that chat is
        # still the one open (select() bumps the generation).
        self._view_lock = threading.RLock()
        self._view_gen = 0
        self._view_n = 0
        self._view_shown = {}  # trait -> ticket of the newest view shown
        reg = sys.modules.setdefault("_qchat_runtime", SimpleNamespace(engines=[]))
        old = getattr(reg, "app", None)
        if old is not None:
            old.dead = True
            if getattr(old, "tr", None):
                old.tr.retire()
            if getattr(old, "learner", None):
                old.learner.retire()
            if old._after_import in STORE.import_hooks:
                STORE.import_hooks.remove(old._after_import)
        reg.app = self
        STORE.import_hooks.append(self._after_import)
        CARDS.on_change = self._cards_changed
        TOOLS.on_call = lambda chat_id, name: self._cards_changed("tool")
        self._scrub_secrets()
        self.w.boot = self.boot()
        self.w.observe(self.on_command, names="command")
        self.refresh_chats()
        chats = self.w.chats
        if chats:
            self.select(chats[0]["id"])
        threading.Thread(target=self._ticker, daemon=True).start()

    # ---------- state out ----------

    def boot(self):
        return {"presets": [{"name": n, "backend": p["backend"], "family": p["family"], "thinking": list(p["thinking"]),
                             "max_ctx": p["max_ctx"], "yarn_max": p["yarn_max"], "yarn_exp": p.get("yarn_exp", False),
                             "size_gb": p.get("size_gb")} for n, p in PRESETS.items()],
                "ctx_choices": CTX_CHOICES, "types": {t: CARDS.schema(t).get("label", t) for t in Cards.TYPE_ORDER},
                "roles": list(Stories.ROLES)}

    def refresh_chats(self):
        stories = {s["id"]: s["title"] for s in STORIES.list()}
        self.w.chats = [{**c, "story_title": stories.get(c["story_id"], "")} for c in STORE.chats()]

    def select(self, chat_id):
        with self._view_lock:  # a view of the chat open before, still being made, is not shown after this
            self._view_gen += 1
            chat = STORE.chat(chat_id) if chat_id else None
            self.engine.active_chat = chat_id or 0
            if not chat:
                self.w.chat, self.w.history, self.w.panels, self.w.story = {}, {"items": [], "total": 0}, {}, {}
                return
            self.limit = EngineView.DISPLAY_LIMIT
            last = getattr(self, "_last_live", {}) or {}
            self.w.live = last if last.get("active") and last.get("chat_id") == chat_id else {}
            self.w.chat = self.chat_info(chat)
            self.w.story = self.story_info(chat)  # before the history: speaker avatars come from the story's cards
            self.w.history = self.engine.display(chat_id, self.limit)
            self.w.panels = self.engine.panels(chat_id)
        self.w.ctx = {"used": self.engine.last_used.get(chat_id, 0), "max": LLM_CLIENT.max_context() if SERVERS.ready() else 0}

    def _view(self, cur, history=False, chat=False, story=False, panels=False):
        """Fresh data of chat `cur` for the screen. It is made outside the lock (a long story takes a while), then
        shown only while `cur` is still the open chat and nothing newer was shown: otherwise a late event of chat A
        would put A's header back while the history shows chat B, and the next message would go to A."""
        with self._view_lock:
            gen = self._view_gen
            self._view_n += 1
            ticket = self._view_n
        out = {}
        if history:
            out["history"] = self.engine.display(cur, self.limit)
        if chat or story:
            row = STORE.chat(cur)
            if row and chat:
                out["chat"] = self.chat_info(row)
            if row and story:
                out["story"] = self.story_info(row)
        if panels:
            out["panels"] = self.engine.panels(cur)
        with self._view_lock:
            if self._view_gen != gen or self._cur() != cur:
                return False
            # the story before the history: speaker avatars come from the story's cards
            for k in ("chat", "story", "history", "panels"):
                if k in out and ticket > self._view_shown.get(k, 0):
                    self._view_shown[k] = ticket
                    setattr(self.w, k, out[k])
        return True

    def chat_info(self, chat):
        return {"id": chat["id"], "title": chat["title"], "kind": chat["kind"], "story_id": chat["story_id"],
                "settings": {k: v for k, v in chat["settings"].items() if k not in ("studio", "avoid", "openers", "offered", "offscreen_sync")},
                "system": chat["system"], "epoch": chat["epoch"],
                "drafts": (chat["settings"].get("studio") or {}).get("drafts") or {},
                "conflicts": self._conflicts(chat)}

    @staticmethod
    def _conflicts(chat):
        if chat["kind"] not in ("rp", "group"):
            return []
        try:
            return [{"where": w, "what": t} for w, t in PROMPT.conflicts(PROMPT.ctx(chat["id"]))]
        except Exception:
            return []

    def story_info(self, chat):
        sid = chat.get("story_id")
        if chat["kind"] == "studio":
            drafts = (chat["settings"].get("studio") or {}).get("drafts") or {}
            cards = []
            for t, ids in drafts.items():
                for cid in ids if isinstance(ids, list) else [ids]:
                    c = CARDS.get(cid)
                    if c:
                        cards.append({"id": cid, "type": c["type"], "name": c["name"]})
            first_char = next((CARDS.get(x["id"]) for x in cards if x["type"] == "character"), None)
            return {"studio": True, "cards": cards,
                    "greetings": (first_char or {}).get("data", {}).get("greetings") or [] if first_char else []}
        if not sid:
            return {}
        s = STORIES.get(sid)
        links = []
        for l in STORIES.card_links(sid):
            c = CARDS.get(l["card_id"])
            if c:
                links.append({"id": c["id"], "role": l["role"], "name": c["name"], "version": l["version"],
                              "latest": c["version"], "avatar": c["avatar"], "fame": fame_level(c["data"].get("fame")),
                              "fame_for": str(c["data"].get("fame_for") or "")})
        return {"id": sid, "title": s["title"], "canon": STORIES.canon(sid, STORE.visible_ids(chat["id"]), chat["id"]),
                "never_forget": s["data"]["never_forget"],
                "cards": links, "pending": [p["text"] for p in STORIES.pending_list(sid, chat["id"])]}

    def _cards_changed(self, card_id):
        """Cards, story, memory and facts change during a turn (Studio, tools): refresh what shows them,
        at most about once a second."""
        with self._cards_lock:
            self._cards_ids.add(card_id)
            if self._cards_timer is None:
                self._cards_timer = threading.Timer(0.8, self._cards_refresh)
                self._cards_timer.daemon = True
                self._cards_timer.start()

    def _cards_refresh(self):
        with self._cards_lock:
            ids, self._cards_ids, self._cards_timer = self._cards_ids, set(), None
        try:
            if self.w.library:
                self.w.library = self.library_info()
            cur = self._cur()
            if cur:
                self._view(cur, story=True)
            # the UI keeps a cache per card id, so each watched card can be sent in turn (last = most recent)
            for wid in list(getattr(self, "_watched", [])):
                if wid in ids or None in ids or "tool" in ids:
                    info = self.card_info(wid)
                    if info:
                        self.w.card = info
            if "tool" in ids:
                self.w.rev = self.w.rev + 1
        except Exception:
            pass

    def library_info(self):
        return {"cards": CARDS.list(), "stories": STORIES.list()}

    def card_info(self, card_id):
        c = CARDS.get(card_id)
        if not c:
            return {}
        return {**c, "fields": CARDS.visible_fields(c), "versions": CARDS.versions(card_id),
                "lore": CARDS.lore(card_id) if c["type"] in ("world", "character") else [],
                "timeline": CARDS.timeline(card_id) if c["type"] == "world" else [],
                "facts": STORE.q("SELECT id, claim, source_url, status FROM facts WHERE world_card_id = ? ORDER BY id DESC LIMIT 200",
                                 (card_id,)) if c["type"] == "world" else []}

    def on_event(self, kind, payload=None):
        w = self.w
        cur = (w.chat or {}).get("id")
        if kind == "live":
            snap = dict(payload or {}, tools=[dict(t) for t in (payload or {}).get("tools", [])])
            self._last_live = snap  # shown again when the user comes back to the generating chat
            if payload and payload.get("chat_id") not in (None, cur):
                return
            now = time.time()
            if payload and payload.get("active") and now - self._live_t < 0.08 and not payload.get("phase"):
                # throttled: make sure the newest state still arrives (a tool chip, the last tokens)
                if getattr(self, "_live_timer", None) is None:
                    def flush():
                        self._live_timer = None
                        last = getattr(self, "_last_live", {})
                        if last.get("chat_id") in (None, (self.w.chat or {}).get("id")):
                            self._live_t = time.time()
                            self.w.live = last
                    self._live_timer = threading.Timer(0.1, flush)
                    self._live_timer.daemon = True
                    self._live_timer.start()
                return
            self._live_t = now
            w.live = snap
        elif kind == "history":
            if payload == cur:
                # building the display takes time: the user may open another chat meanwhile
                self._view(cur, history=True, chat=True, story=True)
            self.refresh_chats()
        elif kind == "panels":
            if payload == cur:
                self._view(cur, panels=True)
        elif kind == "busy":
            w.busy = bool(payload)
        elif kind == "status":
            w.status = payload or ""
        elif kind == "toast":
            w.toast = {"n": time.time(), **payload}
        elif kind == "ctx":
            w.ctx = payload
        elif kind == "chats":
            self.refresh_chats()
        elif kind == "select":
            self.select(payload)
        elif kind == "compose":
            w.compose = {"n": time.time(), "text": payload}
        elif kind == "queue":
            w.queue = int(payload or 0)
        elif kind == "settings" and payload == cur:
            self._view(cur, chat=True)
        elif kind in ("learn", "recall", "variations"):
            req, cid = self.__dict__.setdefault("_asked", {}).pop(kind, (None, None))  # the command that asked
            self._aux(kind, payload, req, cid)
        elif kind == "translate":  # a translation the reader asked for failed (Translator)
            p = payload or {}
            self._aux("translate", {"error": p.get("error") or "Couldn't translate this reply.", "root": p.get("root")},
                      p.get("req"), p.get("chat_id"))
        elif kind == "notice":
            if payload and payload.get("chat_id") == cur:
                w.notice = {"n": time.time(), "text": payload["text"]}
        elif kind == "model":
            w.server = self.server_info()

    def server_info(self):
        st = SERVERS.status()
        gpu = Sys.gpu_line() if not CFG.BASE_URL else None
        return {"phase": "ready" if SERVERS.ready() else st["phase"],
                "preset": st.get("preset") or ("External server" if CFG.BASE_URL else None), "ctx": st.get("ctx"),
                "mtp": st.get("mtp"), "embed": st.get("embed"), "embed_ready": st.get("embed_ready"),
                "embed_model": SERVERS.state.get("embed_model") or "0.6B",
                "warnings": st.get("warnings") or [], "error": st.get("error") or "", "gpu": gpu,
                "installed": SERVERS.installed() or bool(CFG.BASE_URL), "stt": STT.status()}

    def _after_import(self, ok):
        """A database was loaded or restored: nothing shown may keep ids from the old file."""
        if not ok:
            return
        self._scrub_secrets()  # a backup made before keys were taken out of the server logs
        self.w.card = {}
        self.w.live = {}
        self.w.boot = self.boot()
        if self.w.library:
            self.w.library = self.library_info()
        self.refresh_chats()
        self.select(self.w.chats[0]["id"] if self.w.chats else 0)

    @staticmethod
    def _scrub_secrets():
        """Server logs stored before the API key was taken out at the source still hold it (and go into backups and
        exports): take it out of them."""
        try:
            for r in STORE.q("SELECT id, data FROM side_log WHERE kind = 'server_log'"):
                clean = Sys.redact(r["data"])
                if clean != r["data"]:
                    STORE.x("UPDATE side_log SET data = ? WHERE id = ?", (clean, r["id"]))
        except Exception:
            pass

    def _ticker(self):
        last_phase = None
        while not self.dead:
            try:
                info = self.server_info()
                if info["phase"] != last_phase and info["phase"] in ("ready", "failed"):
                    st = SERVERS.status()
                    backend = st.get("backend") or ""
                    cmd_file = CFG.LOG_DIR / f"{backend}.cmd"
                    # the log tail and the command line come without the API key (Sys.tail and _launch redact)
                    STORE.side_log("server_log", {"phase": info["phase"], "preset": st.get("preset"), "ctx": st.get("ctx"),
                                                  "mtp": st.get("mtp"), "warnings": st.get("warnings"),
                                                  "errors": st.get("errors"), "log": Sys.tail(SERVERS.logf.get(backend, ""), 300) if backend else "",
                                                  "cmd": Sys.redact(cmd_file.read_text()) if backend and cmd_file.exists() else ""})
                last_phase = info["phase"]
                self.w.server = info
                self.w.backup = {**BACKUP.status, "dirty": BACKUP.dirty()}
            except Exception:
                pass
            time.sleep(3)

    # ---------- commands in ----------

    def on_command(self, change):
        """A message repeats every command the page has not seen acknowledged (marimo can merge queued updates and
        deliver only the last): run the new ones, skip those already run, then acknowledge."""
        cmd = dict(change["new"] or {})
        sid = cmd.get("sid")
        seen = self.__dict__.setdefault("_seen", {})
        try:
            for one in cmd.get("batch") or [cmd]:
                one = dict(one)
                s = one.pop("_seq", None)
                if sid and s is not None:
                    if s <= seen.get(sid, 0):
                        continue
                    seen[sid] = s  # before it runs: a command that fails is not run again
                self._run_command(one)
        finally:
            if sid:
                self.w.ack = {"sid": sid, "seq": seen.get(sid, 0), "n": time.time()}

    def _run_command(self, cmd):
        """Run one command of the page. Its "req" (the page's request id) is kept as self._req while it runs, for the
        answer; the methods never see it."""
        action = cmd.pop("action", "")
        req = cmd.pop("req", None)
        self._req = req
        try:
            fn = getattr(self, "c_" + action, None)
            if fn is None:
                raise ValueError(f"unknown command: {action}")
            if action in self.BUSY_BLOCKED and self.engine.busy:
                self.w.toast = {"n": time.time(), "text": "Wait for the reply to finish or click Stop first.", "kind": "warn"}
                return
            fn(**{k: v for k, v in cmd.items() if k != "n"})
        except Exception as e:
            self.w.toast = {"n": time.time(), "text": f"{type(e).__name__}: {e}", "kind": "error"}
            self._answer_failure(action, cmd, f"{type(e).__name__}: {str(e)[:300]}", req)
        finally:
            self._req = None

    # These move the active branch or replace data a running reply writes into.
    BUSY_BLOCKED = {"reroll", "edit", "swipe", "branch", "goto", "jump", "delete_msg", "continue", "load_db",
                    "studio_finish", "continue_new"}

    # Commands the page waits on (it shows them loading): the aux kind that answers each, and the fields an error
    # answer echoes (answer field -> command field), so a failure also ends the wait.
    ANSWERS = {"stt": ("stt", {"purpose": "purpose", "ref": "ref"}), "wordorder": ("wordorder", {"text": "text"}),
               "switch_subject": ("switch", {"text": "text"}), "help_write": ("help_write", {"input": "text"}),
               "challenge": ("challenge", {"lang": "lang"}),
               "challenge_check": ("challenge_result", {"ref": "ref", "lang": "lang"}),
               "session": ("session", {}), "translate": ("translate", {"root": "mid"})}

    def _answer_failure(self, action, payload, error, req=None):
        """A command the page waits on failed before it could answer (bad or missing fields): answer with the error."""
        if action not in self.ANSWERS:
            return
        kind, echo = self.ANSWERS[action]
        data = {"error": error, **{k: payload.get(f, "") for k, f in echo.items()}}
        if "root" in data:
            try:
                data["root"] = int(data["root"])
            except (TypeError, ValueError):
                pass
        try:
            self._aux(kind, data, req, self._cur())
        except Exception:
            pass

    def _aux(self, kind, data, req=None, chat_id=None):
        """Every answer to the page goes out here. req (the request id it answers) and chat_id (the chat it is for)
        let the page drop an answer that is no longer wanted: a newer request of that kind, or another chat opened
        meanwhile. Commands that answer from a thread take both before the thread starts."""
        self.w.aux = {"n": time.time(), "kind": kind, "data": data, "req": req, "chat_id": chat_id}

    def _cur(self):
        return (self.w.chat or {}).get("id")

    # chat
    def c_send(self, text="", files=None, kind=None):
        self.engine.send(self._cur(), text, files or [], kind)

    def c_stop(self):
        self.engine.stop_now()

    def c_new(self, kind="chat"):
        cid = self.engine.new_chat(kind)
        self.select(cid)

    def c_select(self, chat_id):
        self.select(int(chat_id))

    def c_delete_chat(self, chat_id):
        # stop that chat's reply and drop its queued messages, even when another chat is open now
        if not self.engine.cancel_chat(int(chat_id)):
            self.w.toast = {"n": time.time(), "text": "The reply in that chat is still stopping; try deleting again in a moment.",
                            "kind": "warn"}
            return
        if not self.engine.forget_chat(int(chat_id)):
            self.w.toast = {"n": time.time(), "text": "A background task is still running; try deleting again in a moment.",
                            "kind": "warn"}
            return
        STORE.delete_chat(int(chat_id))
        self.refresh_chats()
        if int(chat_id) == self._cur():
            self.select(self.w.chats[0]["id"] if self.w.chats else 0)

    def c_rename(self, chat_id, title):
        STORE.x("UPDATE chats SET title = ? WHERE id = ?", (title.strip()[:120] or "Untitled", int(chat_id)))
        self.refresh_chats()
        if int(chat_id) == self._cur():
            self.w.chat = self.chat_info(STORE.chat(int(chat_id)))

    def c_load_more(self):
        self.limit += 150
        if self._cur():
            self._view(self._cur(), history=True)

    def c_settings(self, **updates):
        cid = self._cur()
        if not cid:
            return
        system = updates.pop("system", None)
        if system is not None:
            STORE.x("UPDATE chats SET system = ? WHERE id = ?", (system, cid))
            self.w.toast = {"n": time.time(), "text": "The manual system prompt applies from the next epoch (Apply now)."}
        if updates:
            STORE.chat_settings(cid, **updates)
        self.w.chat = self.chat_info(STORE.chat(cid))
        if "gm_view" in updates:
            self.w.panels = self.engine.panels(cid)

    # speech to text (local Whisper)
    def c_stt(self, b64, mime="", lang="", purpose="", ref=""):
        """Transcribe a recording in a thread; the text comes back as aux "stt" with lang, purpose and ref echoed.
        Every failure is a toast and an aux "stt" {error, purpose, ref}, so the page stops waiting."""
        req, cid = self._req, self._cur()

        def fail(text, kind="warn"):
            self._toast(text, kind)
            self._aux("stt", {"error": text, "purpose": purpose, "ref": ref}, req, cid)
        st = STT.status()
        if st["state"] != "ready":
            if st["state"] == "installing":
                return fail("Whisper is still being set up. Try again in a moment.")
            if st["state"] == "error":
                return fail(f"Local Whisper failed to set up: {st['error'][:400]}", "error")
            # installed earlier (another kernel run), not loaded yet: load it, but never install from here
            if STT.installed() and STT.start(install=False):
                return fail("Loading Whisper. Try again in a moment.")
            return fail("Local Whisper isn't set up. Install it in the settings, or use the browser's speech input.")
        b64 = "".join(str(b64 or "").split())
        if b64.startswith("data:"):
            b64 = b64.partition(",")[2]
        limit = f"The recording is too long (over {STT.MAX_BYTES >> 20} MB)."
        if len(b64) > (STT.MAX_BYTES + 2) // 3 * 4:
            return fail(limit)
        try:
            audio = base64.b64decode(b64, validate=True)
        except ValueError:
            return fail("The recording couldn't be read (bad base64).", "error")
        if not audio:
            return fail("The recording is empty.")
        if len(audio) > STT.MAX_BYTES:
            return fail(limit)

        def job():
            try:
                text = STT.transcribe(audio, mime, lang)
            except Exception as e:
                return fail(f"Speech recognition failed: {type(e).__name__}: {e}", "error")
            self._aux("stt", {"text": text, "lang": lang, "purpose": purpose, "ref": ref}, req, cid)
        threading.Thread(target=job, daemon=True).start()

    def c_stt_install(self):
        if STT.start():
            self._toast("Setting up local Whisper in the background. The first time takes a few minutes.")
        elif STT.status()["state"] == "ready":
            self._toast("Whisper is ready.")
        else:
            self._toast("Whisper is already being set up.")
        self.w.server = self.server_info()

    def c_reroll(self, mid):
        self.engine.reroll(self._cur(), int(mid))

    def c_swipe(self, mid, dir):
        self.engine.swipe(self._cur(), int(mid), int(dir))

    def c_edit(self, mid, text):
        self.engine.edit(self._cur(), int(mid), text)

    def c_continue(self, mid):
        self.engine.continue_msg(self._cur(), int(mid))

    def c_delete_msg(self, mid):
        self.engine.delete_msg(self._cur(), int(mid))

    def c_branch(self, mid):
        self.engine.branch_here(self._cur(), int(mid))

    def c_goto(self, mid):
        STORE.set_head(self._cur(), STORE.deepest(self._cur(), int(mid)))
        self.on_event("history", self._cur())
        self.on_event("panels", self._cur())

    def c_branches(self):
        self._aux("branches", self.engine.branches(self._cur()), self._req, self._cur())

    def c_pin(self, mid, on=True):
        self.engine.pin(int(mid), on)
        self.on_event("history", self._cur())

    def c_chapter(self, mid, title):
        STORE.x("INSERT INTO chapters (chat_id, message_id, title, created) VALUES (?, ?, ?, ?)",
                (self._cur(), int(mid), title or "New chapter", time.time()))
        self.on_event("history", self._cur())

    def c_choose(self, text):
        self.engine.choose(self._cur(), text)

    def c_time_skip(self, label):
        self.engine.time_skip(self._cur(), label)

    def c_compact(self):
        cid = self._cur()

        def job():
            c = PROMPT.ctx(cid)
            used = self.engine.compactor.maybe(cid, TOOLS.specs(c), TOOLS, lambda m: self.on_event("status", m), force=True)
            self.engine.last_used[cid] = used
            self.engine.compact_backoff.pop(cid, None)  # it worked: idle compaction may try again
            self.on_event("status", "")
            self.on_event("history", cid)
            self.on_event("ctx", {"used": used, "max": LLM_CLIENT.max_context()})
        self.engine.run(job)

    def c_apply_now(self):
        PROMPT.new_epoch(self._cur())
        self.on_event("history", self._cur())
        self.w.toast = {"n": time.time(), "text": "Frozen prompt rebuilt with the latest cards and story book."}

    def c_continue_new(self):
        cid = self.engine.continue_in_new_chat(self._cur())
        self.select(cid)

    def c_search(self, q):
        q2 = TXT.fts_query(q)
        rows = STORE.q("SELECT m.id, m.chat_id, c.title, snippet(messages_fts, 0, '[', ']', '…', 14) AS snippet FROM messages_fts "
                       "JOIN messages m ON m.id = messages_fts.rowid JOIN chats c ON c.id = m.chat_id WHERE messages_fts MATCH ? "
                       "ORDER BY bm25(messages_fts) LIMIT 40", (q2,)) if q2 else []
        self._aux("search", {"q": q, "results": rows}, self._req)

    def c_jump(self, chat_id, mid):
        chat_id, mid = int(chat_id), int(mid)
        if mid not in STORE.path_ids(chat_id):
            STORE.set_head(chat_id, STORE.deepest(chat_id, mid))
        self.select(chat_id)
        self.limit = 100000
        self._view(chat_id, history=True)
        self._aux("scroll_to", mid, self._req, chat_id)

    def _asking(self, kind):
        """A command whose answer the engine sends later (event `kind`): keep its request id and chat for it."""
        self.__dict__.setdefault("_asked", {})[kind] = (self._req, self._cur())

    def c_variations(self, card_id, field):
        self._asking("variations")
        self.engine.variations(self._cur(), int(card_id), field)

    def c_card_field(self, card_id, field, value):
        CARDS.set_field(int(card_id), field, value)
        self.w.card = self.card_info(int(card_id))
        chat = STORE.chat(self._cur()) if self._cur() else None
        if chat:
            self.w.story = self.story_info(chat)

    def c_compare(self, a, b):
        self._aux("compare", self.engine.compare(self._cur(), int(a), int(b)), self._req, self._cur())

    def c_notice_clear(self):
        self.w.notice = {}

    def c_note_view(self, mid):
        m = STORE.msg(int(mid))
        self._aux("note", {"note": (m or {}).get("meta", {}).get("ephemeral", "")}, self._req, self._cur())

    def c_side_logs(self, kind=None):
        self._aux("side_logs", STORE.side_logs(self._cur(), kind, 30), self._req, self._cur())

    def c_prompt_view(self):
        self._aux("prompt", self.engine.prompt_view(self._cur()), self._req, self._cur())

    def c_export(self, fmt="md"):
        name, data = self.engine.export_story(self._cur(), fmt)
        self.w.export = {"n": time.time(), "name": name, "b64": base64.b64encode(data).decode()}

    def c_save_db(self):
        # A local download is not the Hugging Face backup: it must not mark the backup as up to date.
        self.w.export = {"n": time.time(), "name": time.strftime("qwen-chat-%Y%m%d-%H%M%S.sqlite"),
                         "b64": base64.b64encode(STORE.export_bytes()).decode()}

    def c_load_db(self, b64):
        STORE.import_bytes(base64.b64decode(b64))  # the import hook resets chats, cards and the library view
        self.w.toast = {"n": time.time(), "text": "Database loaded. The old file was kept as .before-import."}

    def c_impersonate(self, hint=""):
        self.engine.slash(self._cur(), "impersonate", hint)

    def c_learn(self, text):
        self._asking("learn")
        self.engine.learn(self._cur(), text)

    def c_vocab_add(self, term, translation="", note="", example=""):
        term = re.sub(r"\s+", " ", str(term or "")).strip()[:500]
        if not term:
            return self._toast("A card needs a term.", "warn")
        c = PROMPT.ctx(self._cur()) if self._cur() else None
        lang = PROMPT.style(c).get("target_lang", "") if c else ""
        # the same check as the learning pack's cards: "Tisch" is "der Tisch", "über" is "Über"
        ok = not self.learner._known(term) and self.engine.vocab_add(term, translation, note, example, lang)
        self.w.toast = {"n": time.time(), "text": f"'{term}' {'added to the vocabulary list' if ok else 'is already in the list'}."}

    def c_vocab(self):
        self._aux("vocab", {"due": self.engine.vocab_due(), "all": STORE.q("SELECT * FROM vocab ORDER BY id DESC LIMIT 300")},
                  self._req)

    def c_vocab_review(self, vid, grade):
        self.engine.vocab_review(int(vid), int(grade))
        self.c_vocab()

    def c_vocab_delete(self, vid):
        STORE.x("DELETE FROM vocab WHERE id = ?", (int(vid),))
        self.c_vocab()

    def c_recall_test(self):
        self._asking("recall")
        self.engine.recall_test(self._cur())

    def _toast(self, text, kind="info"):
        self.w.toast = {"n": time.time(), "text": text, "kind": kind}

    def c_continuity(self, mid):
        if (STORE.chat(self._cur()) or {}).get("kind") not in ("rp", "group"):
            return self._toast("The continuity check is only for story chats.", "warn")
        if self.engine.run(self.engine._continuity_check, self._cur(), int(mid), True):
            self._toast("Checking continuity…")

    def c_fact_check(self, mid):
        if self.engine.run(self.engine._fact_check, self._cur(), int(mid), True):
            self._toast("Checking facts…")

    # memory
    def c_memory(self, q=""):
        cid = self._cur()
        ctx = MEM.ctx_of(cid) if cid else {"chat_id": None, "story_id": None, "card_ids": []}
        rows = MEM.search(q, ctx, limit=50, kinds=("fact", "summary_core")) if q.strip() else STORE.q(
            "SELECT * FROM memories ORDER BY id DESC LIMIT 100")
        def where(r):
            if not cid or "visible" not in ctx:
                return ""
            return MEM.where(r, ctx)  # user/card memories of a rolled-back turn count as 'other' too
        rows = [{**r, "other_branch": where(r) == "other", "forgotten_here": where(r) == "forgotten"} for r in rows]
        self._aux("memory", {"q": q, "rows": rows, "log": MEM.log(limit=40)}, self._req, cid)

    def c_memory_undo(self, log_id):
        MEM.undo(int(log_id))
        self.c_memory()

    def c_memory_delete(self, mid):
        MEM.forget(int(mid), MEM.ctx_of(self._cur()) if self._cur() else {})
        self.c_memory()

    # characters' memory
    def c_knowledge(self, holder=""):
        cid = self._cur()
        if not cid:
            return
        _, cards = TOOLS._story(cid)
        names = ["player"] + [ch["name"] for ch in (cards or {}).get("character", [])]
        names += [h for h in KNOW.holders(cid) if h not in names]
        holder = holder or names[0]
        self._aux("knowledge", {
            "chat_id": cid, "holder": holder, "holders": names, "rows": KNOW.of(cid, holder),
            "hidden": KNOW.hidden(cid, holder),
            "persona": ((cards or {}).get("persona") or {}).get("name", "")}, self._req, cid)

    def c_knowledge_add(self, holder, text, kind="fakta", truth="benar"):
        cid = self._cur()
        KNOW.add(cid, None, [holder], text, kind, "lihat sendiri", "", truth)  # chat-wide: survives rerolls
        self.c_knowledge(holder)

    def c_knowledge_edit(self, kid, holder, text=None, truth=None):
        KNOW.edit(int(kid), **{k: v for k, v in (("text", text), ("truth", truth)) if v is not None})
        self.c_knowledge(holder)

    def c_knowledge_delete(self, kid, holder):
        cid = self._cur()
        anchor = self._know_anchor(cid) if cid else None
        if anchor:
            KNOW.hide(int(kid), anchor)
        else:
            KNOW.forget(int(kid))  # no message yet: there is no branch to forget it on
        self.c_knowledge(holder)

    def c_knowledge_restore(self, kid, holder):
        if self._cur():
            KNOW.restore(int(kid), self._cur())
        self.c_knowledge(holder)

    @staticmethod
    def _know_anchor(cid):
        """Where a delete in the Story tab forgets: the last player message on the branch (rerolling the reply after it
        keeps the delete; editing that message starts a branch where it is known again), else the newest message."""
        ids = STORE.path_ids(cid)
        for i in reversed(ids):
            m = STORE.msg(i)
            if m and m["role"] == "user":
                return i
        return ids[-1] if ids else None

    # card proposals
    def c_proposals(self):
        if self._cur():
            self._aux("proposals", self.engine.proposals(self._cur()), self._req, self._cur())

    def c_proposals_make(self):
        cid, req = self._cur(), self._req

        if (STORE.chat(cid) or {}).get("kind") not in ("rp", "group"):
            return self._toast("Card proposals are only for story chats.", "warn")

        def job():
            self.engine.propose_cards(cid)
            self._aux("proposals", self.engine.proposals(cid), req, cid)
        if self.engine.run(job):
            self._toast("Drafting proposals…")

    def c_proposal(self, pid, accept):
        self.engine.decide_proposal(self._cur(), int(pid), bool(accept))
        self.c_proposals()
        chat = STORE.chat(self._cur())
        if chat:
            self.w.story = self.story_info(chat)

    # translations
    def c_translate(self, mid):
        """The reader asks for the Indonesian version of a reply: it goes first in the Translator's queue. It shows up
        with the history; a failure answers aux "translate" {error, root}."""
        cid, req, root = self._cur(), self._req, int(mid)

        def fail(text):
            self._aux("translate", {"error": text, "root": root}, req, cid)
        if not cid:
            return fail("Open a chat first.")
        if not self.tr.wanted(cid):
            return fail("This chat gets no Indonesian versions (only story chats with English narration, "
                        "and only while they are on).")
        if not SERVERS.ready():
            return fail("The model server isn't ready yet.")
        self.tr.ask(cid, root, req=req)

    def c_wordorder(self, text):
        """One breakdown at a time, newest request first: lines pointed at in passing are skipped, not queued at the
        model server ahead of the next turn. Cached lines come back at once. A skipped request answers
        {text, skipped: true}, a failed one {text, error}, so the page never keeps waiting."""
        cid, req = self._cur(), getattr(self, "_req", None)
        if not cid:
            return self._aux("wordorder", {"text": text, "error": "Open a chat first."}, req)
        lock = self.__dict__.setdefault("_wo_lock", threading.Lock())
        with lock:
            replaced = getattr(self, "_wo_next", None)
            self._wo_next = (cid, text, req)
            running = getattr(self, "_wo_running", False)
            self._wo_running = True
        if replaced:  # a newer request came before this one started
            self._aux("wordorder", {"text": replaced[1], "skipped": True}, replaced[2], replaced[0])
        if running:
            return  # the running job takes the newest request when it ends
        # its own stop: the reader's Stop is for the reply (and stays set until the next turn), not for this
        halt = getattr(self.tr, "halt", None)

        def job():
            while True:
                with lock:
                    nxt, self._wo_next = getattr(self, "_wo_next", None), None
                    if not nxt:
                        self._wo_running = False
                        return
                cid, text, req = nxt
                try:
                    data = self.tr.word_order(cid, text, stop=halt)
                except Exception:
                    data = None
                if data:
                    self._aux("wordorder", data, req, cid)
                    continue
                fail = "Couldn't break this sentence down. Try again."
                self._aux("wordorder", {"text": text, "error": fail}, req, cid)
                if getattr(self, "_wo_next", None) is None:
                    self._toast(fail, "warn")
        threading.Thread(target=job, daemon=True).start()

    # learning pack (German and English, explained in Indonesian)
    def _learn_job(self, kind, fn, fail, echo=None):
        """Run a learning task beside the widget (it asks the model); its result goes to the page as aux `kind`, and
        so does a failure ({error, ...echo}): the page stops showing it as loading."""
        req, cid, echo = self._req, self._cur(), dict(echo or {})

        def job():
            try:
                data = fn()
            except Exception as e:
                text = str(e) if isinstance(e, LearnError) else f"{fail} ({type(e).__name__}: {str(e)[:200]})"
                self._toast(text, "warn")
                return self._aux(kind, {"error": text, **echo}, req, cid)
            if data:
                self._aux(kind, data, req, cid)
            else:
                self._toast(fail, "warn")
                self._aux(kind, {"error": fail, **echo}, req, cid)
        threading.Thread(target=job, daemon=True).start()

    def c_help_write(self, text, lang=None):
        cid = self._cur()
        self._learn_job("help_write", lambda: self.learner.help_write(cid, text, lang), "Couldn't write that line. Try again.",
                        {"input": text})

    def c_switch_subject(self, text):
        cid = self._cur()
        self._learn_job("switch", lambda: self.learner.switch_subject(cid, text), "Couldn't switch the subject. Try again.",
                        {"text": text})

    def c_correct(self, mid):
        """Check a player message again after its correction failed (same background rules: after the reply)."""
        self.learner.retry_correction(self._cur(), int(mid))
        self._toast("Checking it again…")

    def c_save_card(self, kind, term, translation="", note="", example="", lang=""):
        ok = self.learner.save_card(self._cur(), kind, term, translation, note, example, lang)
        short = term if len(term) <= 60 else term[:57] + "…"
        self._toast(f"'{short}' {'added to your cards' if ok else 'is already in your cards'}.")

    def c_challenge(self, lang="de"):
        cid = self._cur()
        self._learn_job("challenge", lambda: self.learner.challenge(cid, lang),
                        "No story line to practice with yet. Play a few turns first.", {"lang": lang})

    def c_challenge_check(self, answer, ref, lang, prompt_id=""):
        cid = self._cur()
        self._learn_job("challenge_result", lambda: self.learner.challenge_check(cid, answer, ref, lang, prompt_id),
                        "Couldn't check the answer. Try again.", {"ref": ref, "lang": lang})

    def c_session(self):
        cid = self._cur()
        self._learn_job("session", lambda: self.learner.session(cid), "Couldn't put the session together. Try again.")

    def c_skills(self):
        self._aux("skills", self.learner.skills(self._cur()), self._req)

    def c_skill_add(self, lang, skill, points=1):
        self._aux("skills", self.learner.skill_add(lang, skill, points, self._cur()), self._req)

    # pamor
    def c_fame_suggest(self):
        cid, req = self._cur(), self._req
        if (STORE.chat(cid) or {}).get("kind") not in ("rp", "group"):
            return self._toast("Fame suggestions are only for story chats.", "warn")

        def job():
            rows = self.engine.suggest_fame(cid)
            self._aux("fame", {"chat_id": cid, "rows": rows}, req, cid)
        if self.engine.run(job):
            self._toast("Drafting fame suggestions…")

    def c_fame_save(self, items):
        n = 0
        for it in items or []:
            card = CARDS.get(int(it.get("card_id") or 0))
            if not card or card["type"] not in ("character", "persona"):
                continue
            fame = fame_level(it.get("fame"))
            data = {**card["data"], "fame": fame, "fame_for": str(it.get("fame_for") or "").strip()[:200]}
            if (card["data"].get("fame") or "", card["data"].get("fame_for") or "") != (data["fame"], data["fame_for"]):
                CARDS.save(card["id"], card["type"], data)
                n += 1
        self._toast(f"Fame saved for {n} card(s). It enters the prompt after Apply now or the next compaction.")
        chat = STORE.chat(self._cur()) if self._cur() else None
        if chat:
            self.w.story = self.story_info(chat)

    # story threads
    def c_threads(self):
        cid = self._cur()
        if not cid:
            return
        st = WORLD.state(cid, STORE.path_ids(cid))
        rows = THREADS.list(cid, now=st["time"], include_closed=True)
        self._aux("threads", {"chat_id": cid, "rows": rows, "kinds": list(Threads.KINDS)}, self._req, cid)

    def c_thread_add(self, kind, title, due="", who=""):
        cid = self._cur()
        st = WORLD.state(cid, STORE.path_ids(cid))
        THREADS.open(cid, None, kind, title, "", who, due, st["time_text"])
        self.c_threads()

    def c_thread_close(self, tid, status):
        cid = self._cur()
        THREADS.close(cid, None, int(tid), status)
        self.c_threads()

    # story
    def c_canon(self, section, text):
        sid = (self.w.story or {}).get("id")
        if sid:
            # edited here: on this chat's branch (it is what this chat shows), not in the base of every chat
            STORIES.canon_set(sid, section, text, self._cur(), chat_wide=True)
            self.w.story = self.story_info(STORE.chat(self._cur()))

    def c_never_forget(self, items):
        sid = (self.w.story or {}).get("id")
        if sid:
            STORIES.never_forget(sid, items)
            STORIES.pending(sid, self._cur(), "Daftar 'jangan pernah lupa' diperbarui.")
            self.w.story = self.story_info(STORE.chat(self._cur()))

    def c_story_attach(self, card_id, role):
        sid = (self.w.story or {}).get("id")
        if sid:
            STORIES.attach(sid, int(card_id), role)
            STORIES.pending(sid, self._cur(), f"Kartu {role} dipasang: {CARDS.get(int(card_id))['name']}.")
            self.w.story = self.story_info(STORE.chat(self._cur()))

    def c_story_detach(self, card_id, role):
        sid = (self.w.story or {}).get("id")
        if sid:
            STORIES.detach(sid, int(card_id), role)
            self.w.story = self.story_info(STORE.chat(self._cur()))

    def c_start_story(self, cards, title="", greeting=0):
        ids = {k: (int(v) if not isinstance(v, list) else [int(x) for x in v]) for k, v in cards.items() if v}
        cid = self.engine.start_story(ids, title or None, int(greeting or 0))
        self.select(cid)

    def c_studio_start(self):
        cid = self.engine.new_chat("studio", "Studio")
        self.select(cid)

    def c_studio_finish(self, title="", greeting=0):
        chat = STORE.chat(self._cur())
        drafts = (chat["settings"].get("studio") or {}).get("drafts") or {}
        ids = {k: v for k, v in drafts.items()}
        cid = self.engine.start_story(ids, title or None, int(greeting or 0))
        self.select(cid)

    # cards
    def c_library(self):
        self.w.library = self.library_info()

    def c_card_open(self, card_id):
        cid = int(card_id)
        self._watched = [x for x in getattr(self, "_watched", []) if x != cid][-3:] + [cid]
        self.w.card = self.card_info(cid)

    def c_card_new(self, type):
        # New Gaya/GM cards start from the defaults, so a fresh card already plays sensibly.
        base = next((dict(data) for t, _, data in DEFAULT_CARDS if t == type), {})
        cid = CARDS.save(None, type, {**base, "title" if type == "scenario" else "name": "New"})
        self.w.library = self.library_info()
        self.w.card = self.card_info(cid)

    def c_card_save(self, card_id, data, avatar=None, version=None):
        c = CARDS.get(int(card_id))
        if version is not None and c and int(version) != c["version"]:
            self.w.card = self.card_info(int(card_id))
            self.w.toast = {"n": time.time(), "kind": "warn", "long": True,
                            "text": f"The card was changed (version {c['version']}) since the form was opened. Not saved: copy "
                                    f"your changes, load the new version, then save again."}
            return
        CARDS.save(int(card_id), c["type"], data, avatar=base64.b64decode(avatar) if avatar else None)
        self.w.card = self.card_info(int(card_id))
        self.w.library = self.library_info()
        chat = STORE.chat(self._cur()) if self._cur() else None
        if chat:
            self.w.story = self.story_info(chat)
        self.w.toast = {"n": time.time(), "text": "Card saved (new version)."}

    def c_card_delete(self, card_id):
        CARDS.delete(int(card_id))
        self.w.card = {}
        self.w.library = self.library_info()

    def c_card_version(self, card_id, version):
        c = CARDS.get(int(card_id), int(version))
        CARDS.save(int(card_id), c["type"], c["data"])
        self.w.card = self.card_info(int(card_id))

    def c_card_import(self, b64, name=""):
        cid = CARDS.import_any(base64.b64decode(b64), name)
        self.w.library = self.library_info()
        self.w.card = self.card_info(cid)
        self.w.toast = {"n": time.time(), "text": f"Card imported: {CARDS.get(cid)['name']}"}

    def c_card_export(self, card_id, fmt="qcard"):
        c = CARDS.get(int(card_id))
        data = CARDS.export_st_v2(int(card_id)) if fmt == "st" else CARDS.export_qcard(int(card_id))
        safe = re.sub(r"[^\w\- ]+", "", c["name"])[:60] or "card"
        self.w.export = {"n": time.time(), "name": f"{safe}.{'st' if fmt == 'st' else 'qcard'}.json",
                         "b64": base64.b64encode(json.dumps(data, ensure_ascii=False, indent=1).encode()).decode()}

    def c_lore_save(self, card_id, title, text, keys="", kind="istilah", core=False, entry_id=None, known_to=""):
        CARDS.lore_save(int(card_id), title, text, keys, kind, bool(core), int(entry_id) if entry_id else None, known_to)
        self.w.card = self.card_info(int(card_id))

    def c_lore_delete(self, card_id, entry_id):
        CARDS.lore_delete(int(entry_id))
        self.w.card = self.card_info(int(card_id))

    def c_timeline_save(self, card_id, at, title, text="", entry_id=None):
        if not World.parse_time(at):
            raise ValueError("Time format: YYYY-MM-DD HH:MM")
        CARDS.timeline_save(int(card_id), at, title, text, int(entry_id) if entry_id else None)
        self.w.card = self.card_info(int(card_id))

    def c_timeline_delete(self, card_id, entry_id):
        CARDS.timeline_delete(int(entry_id))
        self.w.card = self.card_info(int(card_id))

    def c_schema_get(self, type):
        self._aux("schema", CARDS.schema(type), self._req)

    def c_schema_save(self, schema):
        sch = CARDS.save_schema(schema if isinstance(schema, dict) else json.loads(schema))
        self.w.boot = self.boot()
        self._aux("schema", sch, self._req)
        self.w.toast = {"n": time.time(), "text": f"Schema {sch['type']} saved (version {sch['version']})."}

    # model
    def c_model_switch(self, preset, ctx, mtp=True, embed=True, embed_model=None):
        p = PRESETS[preset]
        if int(ctx) > p["yarn_max"]:
            raise ValueError(f"{preset} allows at most {p['yarn_max']:,} tokens.")
        self.engine.switch_model(preset, int(ctx), bool(mtp), bool(embed), embed_model if embed_model in EMBEDDERS else None)

    def c_model_stop(self):
        SERVERS.stop()
        self.w.server = self.server_info()


CHAT_APP = ChatApp()
mo.ui.anywidget(CHAT_APP.w)
