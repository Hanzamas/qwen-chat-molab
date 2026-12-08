"""A fake OpenAI-compatible server (vLLM-like) for testing the notebook without a GPU.

It answers chat completions with SSE streaming, tool calls, /tokenize with chat messages, /v1/models and /health.
Replies are chosen from the last message, so every feature of the chat has a predictable answer.
"""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

STATE = {"max_len": 200_000, "log": [], "script": [], "fail_next": False,
         # answers chosen by what the last message says, before the script: [{"has": text, "reply": {...} or
         # fn(last message text) -> {...}, "times": n (None: every time)}]; the first rule that matches answers
         "match": [],
         # game prompts answered without a script (opt in: True): the boss voicemail (German, or English with an
         # Indonesian translation and two sentence structures), its blind solve (right) and guess check (wrong), and
         # three quests
         "game": False,
         # the bench's corrections (opt in): {learner text: {"corrected": ..., "types": [...]}, or None for an
         # answer that is no JSON}
         "bench": {}}

# the game answers when STATE["game"] is on: questions whose options do not repeat the voicemail's words
GAME_BOSS_DE = {
    "text": "Hallo, hier ist Frau Weber. Wir treffen uns morgen um neun in der Mensa. Bring bitte dein Buch mit. Bis morgen!",
    "en": "Hi, it's Frau Weber. We meet tomorrow at nine in the Mensa. Please bring your book. See you!",
    "questions": [{"q": "Where do you meet?", "options": ["In the canteen", "At the library", "At the station", "At home"],
                   "answer": 0},
                  {"q": "When?", "options": ["Tomorrow at nine", "Today at nine", "Tomorrow at ten", "On Friday"], "answer": 0},
                  {"q": "What should you bring?", "options": ["Your book", "A pen", "Coffee", "Your phone"], "answer": 0},
                  {"q": "How does she end the message?", "options": ["See you tomorrow", "Good night", "Call me back",
                                                                     "Thanks a lot"], "answer": 0},
                  {"q": "Who is calling?", "options": ["Your teacher", "Your brother", "A doctor", "The landlord"],
                   "answer": 0}],
    "reply_prompt": "Answer her in German (a short phrase is fine)."}
GAME_BOSS_EN = {
    "text": "Hi, it's your teacher. If you finish the essay tonight, we'll check it together tomorrow. I'm going to wait "
            "for you in room twelve, although I have a meeting at ten. Don't forget the blue book!",
    "id": "Hai, ini gurumu. Kalau esainya kelar malam ini, besok kita cek bareng. Aku nunggu kamu di ruang dua belas, "
          "walaupun aku ada rapat jam sepuluh. Jangan lupa buku birunya!",
    "questions": [{"q": "When will you look at the work together?", "options": ["The next day", "This evening", "In an hour",
                                                                              "Next week"], "answer": 0},
                  {"q": "Where will the teacher be?", "options": ["In classroom number 12", "At the meeting", "In the library",
                                                               "At home"], "answer": 0},
                  {"q": "What else does the teacher have to do?", "options": ["Talk with other teachers at 10",
                                                                              "Finish an essay", "Check a book",
                                                                              "Wait in room twelve"], "answer": 0},
                  {"q": "What colour is the book?", "options": ["Like the sky", "Red", "Green", "Black"], "answer": 0},
                  {"q": "Who is calling?", "options": ["Your teacher", "Your brother", "A doctor", "The landlord"],
                   "answer": 0}],
    "reply_prompt": "Answer in English."}
GAME_QUESTS = {"quests": [
    {"title": "Order a coffee", "goal": "Order a coffee at the counter.", "hint_chunks": ["de_kaffee_bitte"],
     "check": "Any order of a coffee counts.", "reward": "The barista smiles."},
    {"title": "Ask for the bill", "goal": "Ask the barista for the bill.", "hint_chunks": ["de_zahlen_bitte"],
     "check": "Any request for the bill counts.", "reward": "She brings it."},
    {"title": "Say thanks", "goal": "Thank the barista for the coffee.", "hint_chunks": ["de_danke"],
     "check": "Any thanks counts.", "reward": "She waves."}]}


def _picks(text, right, wrong=False):
    """Answers to a blind-solve or guess prompt (numbered questions, options "   0) ..."): the right option of each, or
    the one after it."""
    import re
    out, cur = [], None
    for line in text.split("\n"):
        m = re.match(r"^\d+\. (.+)$", line)
        if m:
            cur = m.group(1).strip()
            out.append(0)
            continue
        m = re.match(r"^\s+(\d)\) (.+)$", line)
        if m and cur is not None and m.group(2).strip() == right.get(cur):
            out[-1] = (int(m.group(1)) + (1 if wrong else 0)) % 4
    return out


def _game_reply(text):
    right = {q["q"]: q["options"][q["answer"]] for b in (GAME_BOSS_DE, GAME_BOSS_EN) for q in b["questions"]}
    if "leaves for the player in a roleplay story" in text:
        return {"content": json.dumps(GAME_BOSS_EN if "is learning English" in text else GAME_BOSS_DE, ensure_ascii=False)}
    if "answer each question about it" in text:
        return {"content": json.dumps({"answers": _picks(text, right)})}
    if "voicemail you cannot hear" in text:
        return {"content": json.dumps({"answers": _picks(text, right, wrong=True)})}
    if "Make three different small quests" in text:
        return {"content": json.dumps(GAME_QUESTS)}
    return None

def _reader_reply(text, rules):
    """The reader's opt-in answers (STATE["reader"] = {"fix": {wrong: (right, type)}}): a correction with "types", one
    per fix that applies, in order."""
    if "wrote this in a roleplay chat:" not in text or "Correct the" not in text:
        return None
    learner = text.split("wrote this in a roleplay chat:\n", 1)[1].split("\n\nCorrect the", 1)[0]
    corrected, why, types = learner, [], []
    for wrong, (right, kind) in (rules.get("fix") or {}).items():
        if wrong in corrected:
            corrected = corrected.replace(wrong, right)
            why.append(f"'{right}', not '{wrong}'.")
            types.append(kind)
    return {"content": json.dumps({"corrected": corrected, "natural": corrected, "natural_tr": "", "natural_id": "",
                                   "why": why, "types": types}, ensure_ascii=False)}


def _bench_reply(text, answers):
    """A correction of one of the bench's sentences (STATE["bench"]: learner text -> {"corrected", "types"}, or None:
    an answer that is no JSON)."""
    if "wrote this in a roleplay chat:" not in text or "Correct the" not in text:
        return None
    learner = text.split("wrote this in a roleplay chat:\n", 1)[1].split("\n\nCorrect the", 1)[0]
    if learner not in answers:
        return None
    a = answers[learner]
    if a is None:
        return {"content": "I cannot correct this."}
    types = list(a.get("types") or [])
    return {"content": json.dumps({"corrected": a["corrected"], "natural": a["corrected"], "natural_tr": "",
                                   "natural_id": "", "why": ["fixed"] * len(types), "types": types},
                                  ensure_ascii=False)}


def _quiz_reply(text):
    """The comprehension quiz (GAME_QUIZ): a question about the first German line with its translation in the reply."""
    import re
    m = re.search(r'["„]([^"“„]+)["“]\s*\(([^)]+)\)', text.split("Return ONLY JSON")[0])
    if not m:
        return {"content": json.dumps({"q": "", "options": [], "answer": 0, "quote": ""})}
    quote, en = m.group(1).strip(), m.group(2).strip()
    return {"content": json.dumps({"q": "What does the line say?", "options": [en, "The tram is late.", "I am hungry."],
                                   "answer": 0, "quote": quote, "quote_en": en}, ensure_ascii=False)}


NARRATION = "\n\n".join(
    f"Paragraf {i} dimulai ketika Lotte membuka jendela dan udara dingin masuk ke kamar. "
    f"\"Es ist kalt heute.\" (Hari ini dingin.) katanya sambil merapatkan jaket. "
    f"Di luar, trem lewat dengan bunyi besi yang berderit di rel basah. "
    f"Kamu melihat uap napasnya menggantung sebentar sebelum hilang. "
    f"Dia menunggu jawabanmu dengan alis sedikit terangkat."
    for i in range(1, 7)
)


SYNONYMS = {"coffee": "kopi", "kaffee": "kopi", "tea": "teh", "tee": "teh"}


def _embed(text):
    """Bag of words hashed into 64 dims, with a few synonyms folded together, so a paraphrase can match
    where keyword search cannot."""
    import re
    vec = [0.0] * 64
    for w in re.findall(r"\w+", text.split("Query: ")[-1].lower()):
        w = SYNONYMS.get(w, w)
        vec[sum(map(ord, w)) % 64] += 1.0
    return vec


def _last_text(messages):
    last = messages[-1]
    c = last.get("content")
    if isinstance(c, list):
        return " ".join(p.get("text", "") for p in c if p.get("type") == "text")
    return c or ""


def _matched(text):
    for rule in list(STATE["match"]):
        if rule["has"] in text:
            if rule.get("times") is not None:
                rule["times"] -= 1
                if rule["times"] <= 0:
                    STATE["match"].remove(rule)
            r = rule["reply"]
            return r(text) if callable(r) else r
    return None


def _reply(body):
    msgs = body["messages"]
    hit = _matched(_last_text(msgs)) if STATE["match"] else None
    if hit is not None:
        return hit
    if STATE["script"]:
        return STATE["script"].pop(0)
    text = _last_text(msgs)
    if STATE.get("game"):
        hit = _game_reply(text)
        if hit is not None:
            return hit
    if STATE.get("bench"):
        hit = _bench_reply(text, STATE["bench"])
        if hit is not None:
            return hit
    if STATE.get("reader"):
        hit = _reader_reply(text, STATE["reader"])
        if hit is not None:
            return hit
    if "comprehension question in simple English" in text:
        return _quiz_reply(text)
    last_role = msgs[-1]["role"]
    user_texts = " ".join(_last_text([m]) for m in msgs if m["role"] == "user")
    if "Make action choices" in text:
        return {"content": json.dumps({"problems": [
            {"question": "Lotte menatapmu dari ambang pintu sambil menunggu jawaban yang jujur tentang alasanmu datang.",
             "options": ["Kamu bilang terus terang bahwa kamu kesepian dan ingin ngobrol sebentar sebelum tidur.",
                         "Kamu mengalihkan pembicaraan ke buku di rak dan bertanya buku mana yang paling dia sukai.",
                         "Kamu menawarkan membuat teh di dapur supaya suasananya tidak canggung."]}]})}
    if "Summarize ONLY" in text:
        return {"content": "## Core\nLotte dan pemain ngobrol di kamar WG.\n## Chronology\n- Pesan awal: Lotte membuka jendela.\n"
                           "## Key quotes\n\"Es ist kalt heute.\""}
    if "Condense the following old chronicle summaries" in text:
        return {"content": "## Core\nEra pertama di WG."}
    if "will be compacted into a summary" in text:
        if last_role == "tool":
            return {"content": "done"}
        return {"tool_calls": [{"name": "memory_save", "arguments": json.dumps({"text": "Lotte suka teh.", "scope": "story"})}]}
    if "List the specific factual claims" in text:
        return {"content": json.dumps({"claims": []})}
    if "World time moves forward" in text:
        if last_role == "tool":
            return {"content": "done"}
        return {"tool_calls": [{"name": "world_event", "arguments": json.dumps(
            {"text": "Frau Brunner pulang membawa belanjaan.", "known_to": ["player"], "public": True})}]}
    if "Continue the narration" in text:
        return {"content": "Paragraf tambahan satu dimulai. Kalimat kedua.\n\nParagraf tambahan dua dimulai. Kalimat kedua."}
    if "Continue your last answer" in text:
        return {"content": "lalu dia tertawa kecil."}
    if "questions about specific details" in text:
        return {"content": json.dumps({"qa": [{"q": "Siapa yang membuka jendela?", "a": "Lotte"}]})}
    if "Memory test" in text:
        return {"content": json.dumps({"answers": ["Lotte"]})}
    if "use this structure as a real clause" in text:  # "I did use it" (GAME_CLAIM): the first sentence listed uses it
        sents = [ln[2:] for ln in text.split("sentences the player wrote:")[-1].splitlines() if ln.startswith("- ")]
        return {"content": json.dumps({"used": bool(sents), "quote": sents[0] if sents else ""})}
    if "Explain the sentence below" in text:
        return {"content": json.dumps({"translation": "Hari ini dingin.", "grammar": ["es ist = itu adalah"],
                                       "vocab": [{"term": "kalt", "translation": "dingin", "note": "adjektiva"}]})}
    if "draft of the next message" in text:
        return {"content": "Aku mengangguk pelan dan duduk di kursi meja."}
    if "Change request from the player" in text:
        if last_role == "tool":
            return {"content": "Buku cerita diperbarui."}
        return {"tool_calls": [{"name": "canon_set", "arguments": json.dumps({"section": "Catatan", "text": "Sersan lebih tua."})}]}
    if "CARDTEST" in user_texts:
        if last_role == "tool":
            return {"content": "Kartu dibuat."}
        return {"tool_calls": [
            {"name": "card_draft_update", "arguments": json.dumps({"type": "character", "field": "name", "value": "Weber"})},
            {"name": "memory_save", "arguments": json.dumps({"text": f"Catatan uji {user_texts.count('CARDTEST')}", "scope": "user"})},
            {"name": "card_draft_update", "arguments": json.dumps({"type": "world", "field": "stats",
                                                                   "value": f"lapar, Lapar, 0, 100, {20 + user_texts.count('CARDTEST')}, 4"})}]}
    if "THINKTEST" in user_texts and last_role == "user":
        return {"content": "Selesai mikir.", "slow_think": 0.25,
                "reasoning": "\n".join(f"Baris pikiran {i}: menimbang detail adegan dan fakta." for i in range(80))}
    if "SLOWTEST" in text:
        return {"content": NARRATION + "\n\n" + NARRATION, "slow": 0.15}
    if "TOOLTEST" in user_texts and last_role == "user":
        return {"tool_calls": [
            {"name": "world_advance", "arguments": json.dumps({"minutes": 30})},
            {"name": "status_update", "arguments": json.dumps({"subject": "player", "changes": {"lapar": 10, "location": "Dapur"},
                                                               "reason": "masak"})},
            {"name": "roll", "arguments": json.dumps({"event": "terpeleset", "odds": 0.3})}]}
    return {"content": NARRATION, "reasoning": "Aku menyusun 6 paragraf."}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.startswith("/health"):
            return self._json({"status": "ok"})
        if self.path.startswith("/v1/models"):
            return self._json({"data": [{"id": "qwen-chat", "max_model_len": STATE["max_len"]}]})
        self._json({"error": "not found"}, 404)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        if self.path == "/v1/embeddings":
            return self._json({"data": [{"index": i, "embedding": _embed(t)} for i, t in enumerate(body["input"])]})
        if self.path == "/v1/rerank":  # like llama-server --reranking: P(yes) per document, from shared words here
            STATE.setdefault("rerank_log", []).append(body)
            def words(s):
                return {w.strip(".,!?;:\"'()") for w in s.lower().split()} - {""}
            q = {w for w in words(body.get("query", "")) if len(w) > 3}
            res = []
            for i, d in enumerate(body.get("documents") or []):
                w = {x for x in words(d) if len(x) > 3}
                res.append({"index": i, "relevance_score": round(len(q & w) / (len(w) or 1), 4)})
            return self._json({"results": sorted(res, key=lambda r: -r["relevance_score"])})
        if self.path == "/tokenize":
            return self._json({"count": len(json.dumps(body.get("messages", []), ensure_ascii=False)) // 3})
        if self.path != "/v1/chat/completions":
            return self._json({"error": "not found"}, 404)
        STATE["log"].append(body)
        if STATE["fail_next"]:
            STATE["fail_next"] = False
            return self._json({"error": "boom"}, 500)
        if STATE.get("enforce_len"):  # like vLLM: prompt + max_tokens over the window is a 400 (counted as /tokenize does)
            prompt = len(json.dumps(body.get("messages", []), ensure_ascii=False)) // 3
            if prompt + int(body.get("max_tokens") or 0) > STATE["max_len"]:
                STATE["rejected"] = STATE.get("rejected", 0) + 1
                return self._json({"error": {"message": f"This model's maximum context length is {STATE['max_len']} tokens. "
                                                        f"However, you requested {prompt + int(body.get('max_tokens') or 0)} "
                                                        f"tokens.", "code": 400}}, 400)
        r = _reply(body)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()

        def send(obj):
            line = b"data: " + (obj if isinstance(obj, bytes) else json.dumps(obj).encode()) + b"\n\n"
            self.wfile.write(b"%x\r\n%s\r\n" % (len(line), line))
            self.wfile.flush()

        if r.get("reasoning"):
            parts = [r["reasoning"]] if not r.get("slow_think") else r["reasoning"].split("\n")
            for part in parts:
                send({"choices": [{"index": 0, "delta": {"reasoning_content": part + ("\n" if r.get("slow_think") else "")}}]})
                if r.get("slow_think"):
                    time.sleep(r["slow_think"])
        if r.get("stream_error"):  # vLLM-style error inside the stream, after some text
            send({"choices": [{"index": 0, "delta": {"content": "Awal jawaban. "}}]})
            send({"error": {"message": r["stream_error"], "code": 500}})
            self.wfile.write(b"0\r\n\r\n")
            return
        content = r.get("content", "")
        pieces = 40 if r.get("slow") else 3
        step = max(1, len(content) // pieces + 1)
        for i in range(0, len(content), step):
            send({"choices": [{"index": 0, "delta": {"content": content[i:i + step]}}]})
            if r.get("slow"):
                time.sleep(r["slow"])
        for i, tc in enumerate(r.get("tool_calls") or []):
            send({"choices": [{"index": 0, "delta": {"tool_calls": [
                {"index": i, "id": f"call_{len(STATE['log'])}_{i}", "function": {"name": tc["name"], "arguments": tc["arguments"]}}]}}]})
        finish = r.get("finish") or ("tool_calls" if r.get("tool_calls") else "stop")  # "length": cut off by max_tokens
        send({"choices": [{"index": 0, "delta": {}, "finish_reason": finish}]})
        prompt = len(json.dumps(body["messages"])) // 3
        send({"choices": [], "usage": {"prompt_tokens": prompt, "completion_tokens": len(content) // 3 + 1,
                                       "total_tokens": prompt + len(content) // 3 + 1}})
        send(b"[DONE]")
        self.wfile.write(b"0\r\n\r\n")


class _Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass  # the client closing a stream (Stop) is expected here


def start(port=0):
    srv = _Server(("127.0.0.1", port), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv
