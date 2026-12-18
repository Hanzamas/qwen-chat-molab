import http.client as _http_client
import socket as _socket


class _Lane:
    """Context manager behind LLM.lane(): restores the thread's previous priority on exit."""

    def __init__(self, local, n):
        self.local, self.n = local, n

    def __enter__(self):
        self.prev = getattr(self.local, "p", 0)
        self.local.p = self.n
        return self

    def __exit__(self, *exc):
        self.local.p = self.prev
        return False


class _TraceFrame:
    """One frame of LLM.trace(): its fields, and the requests recorded inside it (inner frames' too)."""

    def __init__(self, llm, fields):
        self.llm, self.fields, self.made = llm, fields, []

    def __enter__(self):
        self.llm._trace_stack().append(self)
        return self

    def __exit__(self, *exc):
        stack = self.llm._trace_stack()
        if self in stack:
            stack.remove(self)
        return False

    def set(self, **fields):
        """Change this frame's fields (the reply's message id once it is known): requests from now on carry them."""
        self.fields.update(LLM._trace_fields(fields))

    @property
    def rids(self):
        return [r for r, _, _ in self.made]

    def ids(self, kinds=None, try_=None):
        """The trace ids of the requests made inside this frame, of these kinds and this try (None: any)."""
        kinds = (kinds,) if isinstance(kinds, str) else kinds
        return [r for r, k, t in self.made if (kinds is None or k in kinds) and (try_ is None or t == try_)]


class LLM:
    """OpenAI-compatible client for the running server (vLLM, or llama.cpp behind the proxy)."""

    # Request priorities (lower runs first when the server schedules by priority): the story reply and its checks,
    # what the reader is waiting for (word order, writing help, an asked translation), and background work.
    STORY, ASKED, BACKGROUND = 0, 1, 5

    TRACE_FIELDS = ("kind", "chat_id", "mid", "try", "turn", "run", "by", "test", "tpl", "pv")

    def __init__(self, servers, tracer=None):
        self.servers = servers
        self._ctx_cache = {}
        self._local = threading.local()
        self.tracer = tracer  # TRACE: every request is recorded there (never its text)

    def lane(self, n):
        """with LLM_CLIENT.lane(LLM.BACKGROUND): requests made by this thread inside the block carry priority n."""
        return _Lane(self._local, n)

    def priority(self):
        """The priority of requests made by the current thread (STORY unless a lane says otherwise)."""
        return getattr(self._local, "p", self.STORY)

    # ---------- the trace ----------

    @classmethod
    def _trace_fields(cls, fields):
        return {("try" if k == "try_" else k): v for k, v in fields.items() if ("try" if k == "try_" else k)
                in cls.TRACE_FIELDS}

    def trace(self, **fields):
        """with LLM_CLIENT.trace(kind="quest", chat_id=..., mid=...): requests this thread makes inside the block are
        recorded in the trace with these fields (kind, chat_id, mid, try_ (the attempt), turn, run, by, test, tpl,
        pv: the prompt version). Frames
        nest like lane(): an inner one's fields win, a None clears one. A request outside any kind is kind "other". The
        frame (.set(**fields), .rids, .ids(kinds, try_))."""
        return _TraceFrame(self, self._trace_fields(fields))

    def _trace_stack(self):
        stack = getattr(self._local, "trace", None)
        if stack is None:
            stack = self._local.trace = []
        return stack

    def trace_now(self):
        """The fields this thread's requests carry now ({} outside any trace frame)."""
        out = {}
        for fr in self._trace_stack():
            out.update(fr.fields)
        return out

    def trace_frame(self):
        """This thread's innermost trace frame, or None."""
        stack = self._trace_stack()
        return stack[-1] if stack else None

    @staticmethod
    def _short_error(err):
        """An error in a few words for the trace, the API key and tokens taken out."""
        text = re.sub(r"\s+", " ", f"{type(err).__name__}: {err}")
        key = str(getattr(CFG, "API_KEY", "") or "")
        if key:
            text = text.replace(key, "[key]")
        text = re.sub(r"(?i)bearer\s+\S+", "Bearer [key]", text)
        return re.sub(r"\bhf_[A-Za-z0-9]{8,}", "[token]", text).strip()[:200]

    def _record(self, t0, acc, err):
        """One request into the trace: what it was for (the trace frames), its lane, time, first token, tokens, finish
        and error. Never its text. Never raises."""
        tracer = self.tracer
        if tracer is None:
            return
        try:
            f = self.trace_now()
            acc = acc if isinstance(acc, dict) else {}
            usage = acc.get("usage") if isinstance(acc.get("usage"), dict) else {}
            first = acc.get("t_think") or acc.get("t_answer")
            kind, attempt = f.get("kind") or "other", int(f.get("try") or 1)
            rid = tracer.add({"at": t0, "chat_id": f.get("chat_id"), "mid": f.get("mid"), "turn": f.get("turn"),
                              "run": f.get("run"), "kind": kind, "lane": self.priority(),
                              "ms": round((time.time() - t0) * 1000),
                              "ttft_ms": round((first - t0) * 1000) if first else None,
                              "prompt_tokens": usage.get("prompt_tokens"), "output_tokens": usage.get("completion_tokens"),
                              "finish": acc.get("finish") or ("error" if err is not None else None), "try": attempt,
                              "error": self._short_error(err) if err is not None else "",
                              "extra": {**{k: f[k] for k in ("by", "test", "tpl", "pv") if f.get(k)},
                                        **({"slot": self._local.last_slot}
                                           if getattr(self._local, "last_slot", None) is not None else {})}})
            self._local.last_slot = None
            if rid:
                for fr in self._trace_stack():
                    fr.made.append((rid, kind, attempt))
        except Exception:
            pass

    def scheduled(self):
        """The server schedules by priority: vLLM started with --scheduling-policy priority. Only then may a request
        carry one (vLLM refuses any priority but 0 under its default policy; llama.cpp has none)."""
        p = self.servers.preset() or {}
        return p.get("backend") == "vllm" and bool(self.servers.state.get("priority"))

    SLOT0_FROM = 8192
    _slot_lock = threading.Lock()
    # The checkers' own small context (Prompt.audit_msgs) starts with this. It shares nothing with the story's prefix:
    # in slot 0 it would only push the story's cache out, so it keeps a background slot whatever its length.
    OWN_PREFIX = "You check one reply of an interactive story"

    def _own_prefix(self, messages):
        first = messages[0] if messages else None
        return isinstance(first, dict) and str(first.get("content") or "").startswith(self.OWN_PREFIX)

    def slot(self, messages=None):
        """llama.cpp started with several slots: the slot the current thread's request goes to (id_slot). The story
        lane keeps slot 0, so the story's cached prompt is never replaced by unrelated work (its other requests share
        the history and only redo the tail); what the reader asked for gets slot 1, background work the others in turn.
        A busy slot makes the request wait for it. None: the server picks (vLLM, or llama.cpp with one slot).
        A long request (messages of SLOT0_FROM tokens or more) goes to slot 0 whatever its lane: side tasks resend the
        story's whole history (Prompt.side), and in another slot that history would be read again and held a second
        time in the one KV pool all slots share (-kvu). Three such copies next to the story's filled a 1M pool while the
        story itself was at 25%. In slot 0 they reuse the story's cache and only add their instruction."""
        p = self.servers.preset() or {}
        n = int(p.get("slots") or 1)
        if p.get("backend") != "llama" or n < 2:
            return None
        lane = self.priority()
        if lane == self.STORY or (messages and not self._own_prefix(messages)
                                  and self.estimate(messages) >= self.SLOT0_FROM):
            return 0
        if lane == self.ASKED or n == 2:
            return 1
        with self._slot_lock:  # two checkers started together get different slots
            self._bg_slot = (getattr(self, "_bg_slot", -1) + 1) % (n - 2)
            return 2 + self._bg_slot

    def _hdr(self):
        return {"Content-Type": "application/json", "Authorization": f"Bearer {CFG.API_KEY}"}

    @staticmethod
    def server_reason(err):
        """The message in an HTTP error's body (llama.cpp and vLLM: {"error": {"message": ...}}; the proxy wraps the
        backend's body as a string). Short, one line; "" when there is none."""
        try:
            text = err.read(4000).decode("utf-8", "replace")
        except Exception:
            return ""
        for _ in range(3):  # the proxy's string may hold the backend's JSON
            try:
                obj = json.loads(text)
            except ValueError:
                break
            if isinstance(obj, dict):
                obj = obj.get("error", obj.get("message", obj.get("detail", "")))
                if isinstance(obj, dict):
                    obj = obj.get("message") or obj.get("type") or ""
            text = str(obj)
        return re.sub(r"\s+", " ", text).strip()[:160]

    def info(self):
        cur = self.servers.current()
        return cur

    def max_context(self):
        """Read max_model_len from the server. Cached per server start, so switching models never keeps
        an old limit (the bug in the previous notebook)."""
        cur = self.servers.current()
        key = (cur["preset_name"], cur["ctx"], self.servers.state.get("started"), cur["base_url"])
        if key not in self._ctx_cache:
            status, body = Sys.http("GET", cur["base_url"] + "/models", headers=self._hdr(), timeout=5)
            try:
                val = int(json.loads(body)["data"][0]["max_model_len"]) if status == 200 else 0
            except (KeyError, IndexError, ValueError, TypeError):
                val = 0
            if not val:
                return cur["ctx"] or 0
            self._ctx_cache = {key: val}
            return val
        return self._ctx_cache.get(key) or cur["ctx"] or 0

    def think_fields(self, kwargs, tokenize=False):
        """The thinking switches of a request body: chat_template_kwargs for Jinja templates; for Mistral's tokenizer
        (family mistral), which refuses any chat_template_kwargs, the reasoning_effort field (not on /tokenize)."""
        if ((self.servers.preset() or {}).get("family")) == "mistral":
            effort = (kwargs or {}).get("reasoning_effort")
            return {"reasoning_effort": effort} if effort and not tokenize else {}
        return {"chat_template_kwargs": kwargs or {}}

    def tokenize(self, messages, tools=None, kwargs=None):
        cur = self.servers.current()
        body = {"model": CFG.SERVED_NAME, "messages": messages, "add_generation_prompt": True,
                **self.think_fields(kwargs, tokenize=True)}
        if tools:
            body["tools"] = tools
        status, text = Sys.http("POST", cur["root_url"] + "/tokenize", body, self._hdr(), timeout=600)
        try:
            d = json.loads(text)
            return int(d.get("count") or len(d.get("tokens") or [])) if status == 200 else self.estimate(messages)
        except (ValueError, TypeError):
            return self.estimate(messages)

    @staticmethod
    def estimate(messages):
        """About 3 characters per token; images count 1500 each."""
        n = 0
        for m in messages:
            c = m.get("content")
            if isinstance(c, list):
                for part in c:
                    n += 1500 if part.get("type") in ("image_url", "video_url") else len(part.get("text", "")) // 3
            else:
                n += len(c or "") // 3
            n += len(m.get("reasoning_content") or "") // 3
        return n

    def chat(self, messages, tools=None, kwargs=None, sampling=None, max_tokens=None, on_delta=None, stop=None,
             tool_choice=None, timeout=7200):
        """Streamed chat completion. Returns {content, reasoning, calls, usage, finish, t_think, t_answer}. Every call is
        recorded in the trace (see trace())."""
        t0, acc, err = time.time(), None, None
        try:
            acc = self._chat(messages, tools, kwargs, sampling, max_tokens, on_delta, stop, tool_choice, timeout)
            return acc
        except BaseException as e:
            err = e
            raise
        finally:
            self._record(t0, acc, err)

    def _chat(self, messages, tools, kwargs, sampling, max_tokens, on_delta, stop, tool_choice, timeout):
        cur = self.servers.current()
        body = {"model": CFG.SERVED_NAME, "messages": messages, "stream": True, "stream_options": {"include_usage": True},
                **(sampling or {}), **self.think_fields(kwargs)}
        if max_tokens:
            body["max_tokens"] = int(max_tokens)
        if tools:
            body["tools"] = tools
            body["tool_choice"] = tool_choice or "auto"
        LLM.spec_safe(body, cur, self.servers.state.get("mtp"))
        if self.scheduled():
            body["priority"] = self.priority()
        if (slot := self.slot(messages)) is not None:
            body["id_slot"] = slot
        self._local.last_slot = slot  # the trace shows which llama.cpp slot served it
        req = urllib.request.Request(cur["base_url"] + "/chat/completions", data=json.dumps(body).encode(), headers=self._hdr())
        acc = {"content": "", "reasoning": "", "calls": {}, "usage": None, "finish": None, "t_think": None, "t_answer": None}
        try:
            resp = urllib.request.urlopen(req, timeout=timeout)
        except urllib.error.HTTPError as e:
            # the server's own reason ("the request exceeds the available context size", "invalid slot") into the
            # error, so the trace says why and not only "Bad Request"
            raise urllib.error.HTTPError(e.url, e.code, f"{e.reason}: {LLM.server_reason(e)}".rstrip(": "),
                                         e.headers, None) from None
        done = threading.Event()
        if stop is not None:
            # Stop must also work while the server is still reading a long prompt and sends nothing:
            # shutting the socket down ends the blocked read, and the server aborts the request.
            def watch():
                while not done.wait(0.25):
                    if stop.is_set():
                        LLM._abort(resp)
                        return
            threading.Thread(target=watch, daemon=True).start()
        try:
            for raw in resp:
                if stop is not None and stop.is_set():
                    acc["finish"] = "stopped"
                    break
                line = raw.decode("utf-8", "replace").strip()
                if line.startswith("error:"):  # llama.cpp reports some failures as an SSE error line
                    raise RuntimeError("Server error: " + line[6:].strip()[:500])
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                chunk = json.loads(data)
                if isinstance(chunk, dict) and chunk.get("error"):  # vLLM sends errors inside the stream
                    err = chunk["error"]
                    raise RuntimeError("Server error: " + str(err.get("message") if isinstance(err, dict) else err)[:500])
                if chunk.get("usage"):
                    acc["usage"] = chunk["usage"]
                for choice in chunk.get("choices") or []:
                    delta = choice.get("delta") or {}
                    r = delta.get("reasoning") or delta.get("reasoning_content")
                    if r:
                        acc["t_think"] = acc["t_think"] or time.time()
                        acc["reasoning"] += r
                    if delta.get("content"):
                        acc["t_answer"] = acc["t_answer"] or time.time()
                        acc["content"] += delta["content"]
                    for tc in delta.get("tool_calls") or []:
                        slot = acc["calls"].setdefault(tc.get("index", 0), {"id": "", "name": "", "arguments": ""})
                        slot["id"] = tc.get("id") or slot["id"]
                        fn = tc.get("function") or {}
                        slot["name"] += fn.get("name") or ""
                        slot["arguments"] += fn.get("arguments") or ""
                    if choice.get("finish_reason"):
                        acc["finish"] = choice["finish_reason"]
                    if (r or delta.get("content")) and on_delta:
                        on_delta(acc)
        except (OSError, ValueError, AttributeError, _http_client.HTTPException):
            if stop is not None and stop.is_set():
                acc["finish"] = "stopped"
            else:
                raise
        finally:
            done.set()
            # Closing the stream makes the server abort the request when Stop is pressed.
            resp.close()
        return acc

    @staticmethod
    def _abort(resp):
        try:
            resp.fp.raw._sock.shutdown(_socket.SHUT_RDWR)
        except Exception:
            pass
        try:
            resp.close()
        except Exception:
            pass

    @staticmethod
    def spec_safe(body, cur, mtp):
        """vLLM's speculative decoding (MTP heads or a drafter) refuses min_p and logit_bias ("not yet supported with
        speculative decoding"). Drop them there; when no top_k is set, a top_k of 64 cuts the tail min_p would have."""
        p = (cur or {}).get("preset") or {}
        if not mtp or p.get("backend") != "vllm":
            return body
        try:
            had_min_p = float(body.get("min_p") or 0) > 0
            no_top_k = int(body.get("top_k") or 0) <= 0
        except (TypeError, ValueError):
            had_min_p, no_top_k = True, True
        if had_min_p and no_top_k:
            body["top_k"] = 64
        body.pop("min_p", None)
        body.pop("logit_bias", None)
        return body

    def complete(self, messages, kwargs=None, sampling=None, max_tokens=4000, tools=None, timeout=7200, stop=None,
                 on_delta=None):
        """Like chat(); tools are sent (for an identical prompt prefix) but not used."""
        return self.chat(messages, tools=tools, kwargs=kwargs, sampling=sampling, max_tokens=max_tokens,
                         tool_choice="none" if tools else None, timeout=timeout, stop=stop, on_delta=on_delta)


LLM_CLIENT = LLM(SERVERS, TRACE)
