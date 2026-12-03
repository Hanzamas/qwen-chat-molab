class Stories:
    """A story ties cards together (world, scenario, style, GM, persona, characters) and holds what changes while
    playing: the story book (canon), the never-forget list, and changes waiting for the next prompt epoch."""

    ROLES = ("world", "scenario", "style", "gm", "persona", "character")

    def __init__(self, store, cards):
        self.store, self.cards = store, cards

    def create(self, title, card_ids):
        """card_ids: {"world": id, "scenario": id, "style": id, "gm": id, "persona": id, "character": [ids]}"""
        now = time.time()
        sid = self.store.x("INSERT INTO stories (title, data, created, updated) VALUES (?, ?, ?, ?)",
                           (title, json.dumps({"canon": {}, "never_forget": []}), now, now))
        for role, ids in card_ids.items():
            for cid in ids if isinstance(ids, list) else [ids]:
                if cid:
                    self.attach(sid, cid, role)
        return sid

    def get(self, story_id):
        s = self.store.one("SELECT * FROM stories WHERE id = ?", (story_id,)) if story_id else None
        if s:
            s["data"] = json.loads(s["data"] or "{}")
            s["data"].setdefault("canon", {})
            s["data"].setdefault("never_forget", [])
        return s

    def list(self):
        return self.store.q("SELECT id, title, updated FROM stories ORDER BY updated DESC")

    def _save_data(self, story_id, data):
        self.store.x("UPDATE stories SET data = ?, updated = ? WHERE id = ?", (json.dumps(data), time.time(), story_id))

    def attach(self, story_id, card_id, role, version=None):
        if role != "character":
            self.store.x("DELETE FROM story_cards WHERE story_id = ? AND role = ?", (story_id, role))
        c = self.cards.get(card_id)
        self.store.x("INSERT OR REPLACE INTO story_cards (story_id, card_id, role, version) VALUES (?, ?, ?, ?)",
                     (story_id, card_id, role, version or (c["version"] if c else 1)))

    def detach(self, story_id, card_id, role):
        self.store.x("DELETE FROM story_cards WHERE story_id = ? AND card_id = ? AND role = ?", (story_id, card_id, role))

    def card_links(self, story_id):
        return self.store.q("SELECT card_id, role, version FROM story_cards WHERE story_id = ? ORDER BY role, card_id",
                            (story_id,))

    def cards_of(self, story_id, latest=False):
        """{role: card} for single roles, {"character": [cards]} for characters. Uses the pinned card version
        unless latest=True."""
        out = {"character": []}
        for link in self.card_links(story_id) if story_id else []:
            c = self.cards.get(link["card_id"], None if latest else link["version"])
            if not c:
                continue
            if link["role"] == "character":
                out["character"].append(c)
            else:
                out[link["role"]] = c
        return out

    def refresh_versions(self, story_id):
        """Point the story at the newest version of each card (done at a new prompt epoch). The story remembers the
        newest pending note at that moment (pending_baked): a prompt frozen from these versions already holds every
        story-wide note up to it."""
        with self.store.lock:
            for link in self.card_links(story_id):
                c = self.store.one("SELECT version FROM cards WHERE id = ?", (link["card_id"],))
                if c and c["version"] != link["version"]:
                    self.store.x("UPDATE story_cards SET version = ? WHERE story_id = ? AND card_id = ? AND role = ?",
                                 (c["version"], story_id, link["card_id"], link["role"]))
            s = self.get(story_id)
            if s:
                top = self.store.one("SELECT COALESCE(MAX(id), 0) AS m FROM pending_changes")["m"]
                if s["data"].get("pending_baked") != top:
                    s["data"]["pending_baked"] = top
                    self._save_data(story_id, s["data"])

    def pending_baked(self, story_id):
        s = self.get(story_id)
        return int((s or {}).get("data", {}).get("pending_baked") or 0)

    def outdated(self, story_id):
        rows = self.store.q("SELECT sc.card_id, c.name, sc.version, c.version AS latest FROM story_cards sc "
                            "JOIN cards c ON c.id = sc.card_id WHERE sc.story_id = ? AND c.version > sc.version", (story_id,))
        return rows

    # ---------- canon and never-forget ----------

    def canon_set(self, story_id, section, text, chat_id=None, message_id=None, chat_wide=False):
        """message_id given (the model wrote it during a turn): logged on that branch. chat_wide (edited in the UI
        while a chat is open): logged for that whole chat. Neither: changes the base every chat of the story starts from."""
        if chat_wide and chat_id:
            self.store.x("INSERT INTO canon_log (story_id, chat_id, message_id, section, text, created) VALUES (?, ?, NULL, ?, ?, ?)",
                         (story_id, chat_id, section, text.strip(), time.time()))
        elif message_id:
            self.store.x("INSERT INTO canon_log (story_id, chat_id, message_id, section, text, created) VALUES (?, ?, ?, ?, ?, ?)",
                         (story_id, chat_id, message_id, section, text.strip(), time.time()))
        else:
            s = self.get(story_id)
            if text.strip():
                s["data"]["canon"][section] = text.strip()
            else:
                s["data"]["canon"].pop(section, None)
            self._save_data(story_id, s["data"])
        self.pending(story_id, chat_id, f"Story book · {section}: {text.strip() or '(removed)'}",
                     message_id=message_id, chat_only=bool(chat_wide or message_id))

    def canon(self, story_id, visible=None, chat_id=None):
        """Sections as they are on a branch: the base, then the logged changes whose message is visible, in the order
        of the path (a late change written for an old message, like compaction notes on its cutoff, never overrides
        a newer turn's change)."""
        s = self.get(story_id)
        if not s:
            return {}
        out = dict(s["data"]["canon"])
        if visible is not None:
            rows = [r for r in self.store.q("SELECT id, chat_id, message_id, section, text, created FROM canon_log "
                                            "WHERE story_id = ? ORDER BY id", (story_id,))
                    # a turn's change counts on its branch; a manual edit (no message) counts in its whole chat
                    if r["message_id"] in visible or (not r["message_id"] and chat_id and r["chat_id"] == chat_id)]
            for r in self.store.replay_order(rows, visible) if rows else []:
                if r["text"]:
                    out[r["section"]] = r["text"]
                else:
                    out.pop(r["section"], None)
        return out

    def canon_text(self, story_id, limit=48000, visible=None, chat_id=None):
        s = self.get(story_id)
        if not s:
            return ""
        parts = [f"### {k}\n{v}" for k, v in self.canon(story_id, visible, chat_id).items()]
        nf = s["data"]["never_forget"]
        if nf:
            parts.append("### Never forget\n" + "\n".join(f"- {x}" for x in nf))
        return "\n\n".join(parts)[:limit]

    def never_forget(self, story_id, items):
        s = self.get(story_id)
        s["data"]["never_forget"] = [x.strip() for x in items if x and x.strip()]
        self._save_data(story_id, s["data"])

    def pending(self, story_id, chat_id, text, message_id=None, chat_only=False):
        """A change waiting for the next epoch. Story-wide (a card edited) unless chat_only: then it is this chat's,
        and with message_id only on that turn's branch."""
        self.store.x("INSERT INTO pending_changes (story_id, chat_id, text, created, message_id) VALUES (?, ?, ?, ?, ?)",
                     (None if chat_only else story_id, chat_id, text[:2000], time.time(), message_id))

    # Prefixes of pending lines written before the prompts were in English, read as the English ones.
    PENDING_OLD = (("Buku cerita · ", "Story book · "), ("Kartu ", "Card "))

    def _frozen_view(self, chat_id):
        """What the chat's current frozen prompt already holds: (story-wide notes up to this id, the head it was built
        on, when it was built). No frozen prompt yet: the next one is built from the story's card versions as they
        are now, and from the whole path."""
        snap = self.store.one("SELECT s.pending_seen, s.head_id, s.created FROM snapshots s JOIN chats c ON c.id = s.chat_id "
                              "AND c.epoch = s.epoch WHERE s.chat_id = ?", (chat_id,)) if chat_id else None
        if snap is None:
            chat = self.store.chat(chat_id) if chat_id else None
            return (self.pending_baked((chat or {}).get("story_id")) if chat else 0), None, None
        return snap["pending_seen"] or 0, snap["head_id"], snap["created"]

    def pending_list(self, story_id, chat_id):
        """Changes made since this chat's prompt was frozen, newest per section or field. Story-wide notes count until
        this chat's own prompt holds them (another chat's new epoch does not take them away). A turn's story book
        change counts on its branch unless the frozen prompt already has it: written before that prompt was built,
        for a message up to the head it was built on."""
        rows = self.store.q("SELECT id, story_id, text, message_id, created FROM pending_changes WHERE (story_id = ? AND "
                            "story_id IS NOT NULL) OR chat_id = ? ORDER BY id", (story_id, chat_id))
        seen, head, made = self._frozen_view(chat_id)
        vis = self.store.visible_ids(chat_id) if chat_id and any(r["message_id"] for r in rows) else set()
        pos = getattr(vis, "pos", {})
        if head and head not in pos:
            # built on a head no longer on the path: the next prompt is built again from this path, with all of it
            upto, made = len(pos), float("inf")
        else:
            upto = pos.get(head, -1)

        def news(r):
            if not r["message_id"]:
                return not (r["story_id"] and r["id"] <= seen)
            if r["message_id"] not in vis:
                return False
            return not (head and made is not None and r["created"] <= made and pos.get(r["message_id"], len(pos)) <= upto)
        rows = [r for r in rows if news(r)]
        latest = {}
        for r in rows:  # "Story book · Section: ..." / "Card X · field: ...": one line per section or field
            head = r["text"].split(":", 1)[0]
            for old, new in self.PENDING_OLD:
                if head.startswith(old) and " · " in head:
                    head = new + head[len(old):]
            key = head if " · " in head else f"#{r['id']}"
            latest[key] = r
        return sorted(latest.values(), key=lambda r: r["id"])

    def clear_pending(self, story_id, chat_id):
        """A new epoch of this chat: its prompt now holds its chat-wide changes, so they go. Story-wide notes stay for
        the story's other chats (this chat's frozen prompt records how far it has them, see pending_list), and a
        turn's change stays for the branches where it is still news."""
        self.store.x("DELETE FROM pending_changes WHERE chat_id = ? AND story_id IS NULL AND message_id IS NULL", (chat_id,))


STORIES = Stories(STORE, CARDS)
