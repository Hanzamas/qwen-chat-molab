import json
import pytest
import time

from conftest import wait_idle
from test_core import _story


def test_studio_tools(engine, nb):
    T, C, S = nb["TOOLS"], nb["CARDS"], nb["STORE"]
    chat = engine.new_chat("studio", "Studio uji")
    res, failed, _ = T.call(chat, None, "card_draft_update", json.dumps({"type": "character", "field": "name", "value": "Mira"}))
    assert not failed, res
    cid = json.loads(res)["card_id"]
    T.call(chat, None, "card_draft_update", json.dumps({"type": "character", "card_id": cid, "field": "speech_samples",
                                                         "value": ["Hm.", "Nein!"]}))
    assert C.get(cid)["data"]["speech_samples"] == ["Hm.", "Nein!"] and C.get(cid)["version"] == 2
    res, failed, _ = T.call(chat, None, "lore_add", json.dumps({"title": "Kiez", "text": "lingkungan"}))
    assert failed and "world card" in res  # no world yet
    T.call(chat, None, "card_draft_update", json.dumps({"type": "world", "field": "name", "value": "Berlin"}))
    res, failed, _ = T.call(chat, None, "lore_add", json.dumps({"title": "Kiez", "text": "lingkungan", "keys": "kiez"}))
    assert not failed, res
    res, failed, _ = T.call(chat, None, "timeline_add", json.dumps({"at": "kemarin", "title": "x"}))
    assert failed
    res, failed, _ = T.call(chat, None, "timeline_add", json.dumps({"at": "2026-12-24 18:00", "title": "Malam Natal"}))
    assert not failed
    drafts = S.chat(chat)["settings"]["studio"]["drafts"]
    assert drafts["character"] == [cid] and drafts["world"]
    note = nb["STUDIO_EPHEMERAL"](nb["PROMPT"].ctx(chat))
    assert "Mira" in note and "Malam Natal" in note


def test_card_update_from_rp(engine, nb, fake):
    chat, _ = _story(nb, engine)
    sid0 = nb["STORE"].chat(chat)["story_id"]
    lotte = nb["STORIES"].cards_of(sid0)["character"][0]["id"]  # other tests made their own "Lotte Braun" cards
    v = nb["CARDS"].get(lotte)["version"]
    fake["script"] += [{"tool_calls": [{"name": "card_update", "arguments": json.dumps({"card": "Lotte", "field": "age", "value": "24"})}]},
                       {"content": "Umur Lotte jadi 24."}]
    engine.send(chat, "((ubah: Lotte umurnya 24))")
    wait_idle(engine)
    card = nb["CARDS"].get(lotte)
    assert card["data"]["age"] == "24" and card["version"] == v + 1
    sid = nb["STORE"].chat(chat)["story_id"]
    assert any("Lotte Braun · age: 24" in p["text"] for p in nb["STORIES"].pending_list(sid, chat))
    assert nb["STORE"].side_logs(chat, "studio_change")


def _real_world_story(nb, engine):
    C = nb["CARDS"]
    world = C.save(None, "world", {"name": "Westfront", "realworld": "ya", "wiki_lang": "de"})
    lotte = C.save(None, "character", {"name": "Feldwebel Kraus"})
    chat = engine.start_story({"world": world, "character": [lotte]})
    nb["STORE"].chat_settings(chat, length="pendek")
    return chat, world


def _fake_wiki(nb, monkeypatch):
    web = nb["WEB"]
    monkeypatch.setattr(web, "wiki_search", lambda q, langs=("de",), limit=3: json.dumps(
        {"results": [{"lang": "de", "title": "Schlacht an der Somme", "url": "https://de.wikipedia.org/wiki/Schlacht_an_der_Somme"}]}))
    monkeypatch.setattr(web, "wiki_read", lambda title, lang="de", max_chars=8000: json.dumps(
        {"title": title, "url": "https://de.wikipedia.org/wiki/Schlacht_an_der_Somme", "text": "Die Schlacht begann am 1. Juli 1916."}))


def test_fact_check_flow_and_lookup(engine, nb, fake, monkeypatch):
    _fake_wiki(nb, monkeypatch)
    chat, world = _real_world_story(nb, engine)
    fake["script"].append({"content": "Serangan Somme dimulai 3 Juli 1916. Kraus menatap parit."})
    engine.send(chat, "Kapan serangan dimulai?")
    wait_idle(engine)
    mid = nb["STORE"].chat(chat)["head_id"]
    fake["script"] += [{"content": json.dumps({"claims": ["Serangan Somme dimulai 3 Juli 1916"]})},
                       {"content": json.dumps({"verdict": "false", "correction": "Dimulai 1 Juli 1916.",
                                               "fact": "Pertempuran Somme dimulai 1 Juli 1916."})}]
    warnings = engine._fact_check(chat, mid, True)
    assert warnings and warnings[0]["correction"] == "Dimulai 1 Juli 1916."
    assert nb["STORE"].msg(mid)["meta"]["fact_warnings"]
    res, _, _ = nb["TOOLS"].call(chat, None, "fact_lookup", json.dumps({"query": "Somme dimulai"}))
    assert "1 Juli 1916" in res and "wikipedia" in res
    assert nb["STORE"].side_logs(chat, "fact_check")


def test_strict_fact_mode_rewrites(engine, nb, fake, monkeypatch):
    _fake_wiki(nb, monkeypatch)
    chat, _ = _real_world_story(nb, engine)
    nb["STORE"].chat_settings(chat, fact_mode="ketat")
    fake["script"] += [{"content": "Serangan dimulai 3 Juli 1916."},
                       {"content": json.dumps({"claims": ["Serangan Somme dimulai 3 Juli 1916"]})},
                       {"content": json.dumps({"verdict": "salah", "correction": "Dimulai 1 Juli 1916.", "fact": "Somme 1 Juli 1916."})},
                       {"content": "Serangan dimulai 1 Juli 1916, pagi berkabut."}]
    engine.send(chat, "Kapan serangan dimulai?")
    wait_idle(engine, 60)
    last = engine.display(chat)["items"][-1]
    assert "1 Juli 1916" in last["content"] and last["swipe"] == [2, 2], last
    rewrite = next(b for b in reversed(fake["log"]) if "pagi berkabut" not in json.dumps(b) and "Fact corrections" in json.dumps(b["messages"][-1]))
    assert rewrite
    assert any(t.get("kind") == "warn" for t in engine.events.of("toast"))


def test_turn_note_and_side_logs(engine, nb):
    chat, _ = _story(nb, engine)
    engine.send(chat, "Halo Lotte.")
    wait_idle(engine)
    user = next(i for i in engine.display(chat)["items"] if i["kind"] == "user")
    assert user["has_note"]
    note = nb["STORE"].msg(user["id"])["meta"]["ephemeral"]
    assert "World time" in note
    engine.slash(chat, "impersonate", "")
    wait_idle(engine)
    assert nb["STORE"].side_logs(chat, "impersonate")[0]["data"]["draft"].startswith("Aku")


def test_meta_set_does_not_dirty_when_unchanged(nb):
    S = nb["STORE"]
    S.meta_set("server", {"preset": "x", "ctx": 1})
    rev = S.rev
    S.meta_set("server", {"preset": "x", "ctx": 1})
    assert S.rev == rev


def test_compare_branches(engine, nb, fake):
    chat, _ = _story(nb, engine)
    engine.send(chat, "Aku duduk.")
    wait_idle(engine)
    first = nb["STORE"].chat(chat)["head_id"]
    fake["script"].append({"content": "Versi kedua narasi."})
    engine.reroll(chat, first)
    wait_idle(engine)
    second = nb["STORE"].chat(chat)["head_id"]
    cmp = engine.compare(chat, first, second)
    assert cmp["a"] and cmp["b"] and cmp["b"][0]["content"].startswith("Versi kedua")


def test_history_search_hybrid(engine, nb, monkeypatch):
    import os
    monkeypatch.setenv("QCHAT_EMBED_URL", os.environ["QCHAT_BASE_URL"].removesuffix("/v1"))
    chat = engine.new_chat("chat", "kopi")
    S = nb["STORE"]
    mid = S.add_message(chat, None, "user", "Pagi ini aku minum kopi tubruk di dapur.")
    nb["EMB"].backfill()
    for _ in range(300):
        if S.one("SELECT 1 AS x FROM vectors WHERE kind = 'msg' AND ref_id = ?", (mid * 100,)):
            break
        time.sleep(0.05)
    nb["EMB"].cache.clear()
    res, failed, _ = nb["TOOLS"].call(chat, None, "history_search", json.dumps({"query": "coffee"}))
    assert not failed and any(r["id"] == mid for r in json.loads(res)["results"]), res


def test_away_notice(engine, nb):
    chat, _ = _story(nb, engine)
    nb["STORE"].chat_settings(chat, world_sync=time.time() - 2 * 3600)
    engine.send(chat, "Aku pulang.")
    wait_idle(engine)
    notes = engine.events.of("notice")
    assert notes and notes[-1]["text"].startswith("While you were away") and "Frau Brunner" in notes[-1]["text"]


def test_server_failure_diagnosis(nb, tmp_path):
    SM = nb["ServerManager"]
    humming = ("RuntimeError: NVRTCCompiler failed with exit code 1; source and compiler logs: " + str(tmp_path) +
               "\n  File humming/kernel/repack_weight.py")
    (tmp_path / "compile.log").write_text("error: identifier __nv_fp8_e4m3 is undefined")
    assert not SM.SPEC_ERROR.search(humming)
    assert "__nv_fp8_e4m3" in SM.jit_logs(humming)
    assert "linear_backend_per_quant" in SM.hint(humming, {})
    assert SM.SPEC_ERROR.search("ValueError: speculative config for draft model is invalid")
    # the startup dump of the options names speculative_config in every MTP log: only error lines count
    dump = "INFO 12-21 05:20:01 [core.py:93] Initializing engine with config: speculative_config=SpeculativeConfig(method='mtp')"
    dg = ("(EngineCore pid=9145) ERROR 12-21 05:22:54 [core.py:1831] RuntimeError: Assertion error "
          "(csrc/apis/attention.hpp:142): num_heads == 16 or num_heads == 32 or num_heads == 64")
    assert not SM.spec_failed(dump + "\n" + dg)
    assert SM.spec_failed(dump + "\nERROR [core.py:1831]   File \"vllm/v1/spec_decode/eagle.py\", line 1\n" + dg)


OBL = "Qwen4 35B-A3B OBLITERATED FP8 + multilingual fix · vLLM"
RP = "Qwen4 35B-A3B StyleTune Q8_0 + multilingual fix · llama.cpp"
UNB = "Qwen4 35B-A3B Unbound v1.2 FP8 · vLLM"
ATOM = "Qwen4 35B-A3B AtomicChat Uncensored 1.8 FP8 + multilingual fix · vLLM"
DEAL = "Qwen4 35B-A3B dealignai UNCENSORED Q8_0 + multilingual fix · llama.cpp"
RPU = "Qwen4 35B-A3B RP-Uncensored v4 Q8_0 · llama.cpp"
M5H = "Mistral 5 Nano 95B-A7B Heretic MXFP4 · vLLM"
M5U = "Mistral 5 Nano 95B-A7B Uncensored (OpenUncensored) MXFP4 · vLLM"
M5K = "Mistral 5 Nano 95B-A7B Abliterated (kitaniai) MXFP4 · vLLM"
HAU = "Qwen4 35B-A3B HauhauCS Uncensored Balanced Q8_K_P · llama.cpp"


def test_only_the_qwen4_presets_are_left(nb):
    assert list(nb["PRESETS"]) == [OBL, UNB, ATOM, RP, DEAL, RPU, HAU, M5H, M5U, M5K]


def test_unbound_runs_like_obliterated_without_the_lpf_lora(nb):
    SM, P = nb["SERVERS"], nb["PRESETS"]
    p, o = P[UNB], P[OBL]
    assert p["repo"] == "nokeepai/Qwen4-35B-A3B-Unbound-FP8" and len(p["revision"]) == 40
    assert "lm_lora" not in p and "lora" not in p  # its own multilingual cleanup; LPF was fitted to stock lm_head
    SM.state["embed"] = False
    cmd, ref = SM._vllm_cmd(p, {"model": "/m"}, 1048576, True), SM._vllm_cmd(o, {"model": "/m"}, 1048576, True)
    assert cmd == ref  # same architecture and FP8 layout: the same flags
    smp = p["sampling"]
    assert (smp["temperature"], smp["top_p"], smp["top_k"], smp["min_p"], smp["repetition_penalty"]) == \
        (0.7, 0.95, 20, 0.05, 1.0)  # the card's RP sampler


def test_vllm_draft_model_goes_into_the_speculative_config(nb):
    SM, P = nb["SERVERS"], nb["PRESETS"]
    p = dict(P[OBL], mtp="draft", spec_extra=None)
    SM.state["embed"] = False
    cmd = SM._vllm_cmd(p, {"model": "/m", "draft": "/d"}, 262144, True)
    spec = json.loads(cmd[cmd.index("--speculative-config") + 1])
    assert spec == {"model": "/d", "num_speculative_tokens": 3}


def test_qwen4_obliterated_vllm_cmd_follows_the_qwen4_recipe(nb):
    SM, P = nb["SERVERS"], nb["PRESETS"]
    p = P[OBL]
    SM.state["embed"] = False
    cmd = SM._vllm_cmd(p, {"model": "/m"}, 1048576, True)
    arg = lambda k: cmd[cmd.index(k) + 1]
    assert "--trust-remote-code" in cmd and "--hf-overrides" not in cmd  # 1M is native: no YaRN
    assert "--chat-template" not in cmd  # native Qwen4 in vLLM: the repo's own template
    assert arg("--reasoning-parser") == "qwen4" and arg("--tool-call-parser") == "qwen4"
    assert json.loads(arg("--speculative-config")) == {"method": "mtp", "num_speculative_tokens": 3,
                                                       "index_share_for_mtp_iteration": True}
    assert arg("--kv-cache-dtype") == "nvfp4" and arg("--attention-config.indexer_kv_dtype") == "fp8"
    assert "--disable-flashinfer-autotune" in cmd and arg("--max-model-len") == "1048576"
    kw = json.loads(arg("--default-chat-template-kwargs"))
    assert kw["reasoning_effort"] == "xhigh"
    assert nb["thinking_kwargs"](p, "medium")["reasoning_effort"] == "high"  # Qwen4 has no "medium"
    smp = p["sampling"]
    assert (smp["temperature"], smp["min_p"], smp["top_k"]) == (0.7, 0.08, 0)  # the card's sampler


def test_qwen4_styletune_gguf_uses_its_own_mtp_head_lora_and_four_slots(nb, monkeypatch):
    SM, P = nb["SERVERS"], nb["PRESETS"]
    name = RP
    p = P[name]
    fetched, launched = [], []
    monkeypatch.setattr(SM, "installed", lambda: True)
    monkeypatch.setattr(SM, "fetch", lambda repo, rev, fn=None, log=None, allow=None: fetched.append(fn) or f"/f/{fn}")
    monkeypatch.setattr(SM, "_launch", lambda p, files, ctx, mtp: launched.append((files, ctx, mtp)))
    monkeypatch.setattr(SM, "_watch", lambda *a: None)
    monkeypatch.setattr(SM, "stop", lambda keep_embed=False: None)
    SM.start(name, 1048576, mtp=True)
    # the MTP layer is inside the GGUF: no drafter download
    assert fetched == ["Qwen4-35B-A3B-StyleTune.Q8_0.gguf", "mmproj-Qwen4-35B-A3B-Q8_0.gguf",
                       "qwen4-35b-a3b-multilingual-fix.gguf"]
    files, ctx, mtp = launched[0]
    cmd = SM._llama_cmd(p, files, ctx, mtp)
    arg = lambda k: cmd[cmd.index(k) + 1]
    assert arg("-np") == "4" and "-kvu" in cmd and "--no-cache-idle-slots" in cmd
    # -c is the pool: the story's 1M plus 262K for each of the 3 other slots; the chat sees 1M
    assert arg("-c") == str(1048576 + 3 * 262144) and "--rope-scaling" not in cmd
    c400 = SM._llama_cmd(p, files, 409600, mtp)
    assert c400[c400.index("-c") + 1] == str(409600 + 3 * 262144)
    assert nb["CTX_CHOICES"]["400K"] == 409600
    assert arg("--lora") == "/f/qwen4-35b-a3b-multilingual-fix.gguf" and arg("--mmproj") == "/f/mmproj-Qwen4-35B-A3B-Q8_0.gguf"
    assert arg("--spec-type") == "draft-mtp" and "-md" not in cmd
    assert arg("--spec-draft-n-max") == "1"  # llama.cpp #33673: 2+ draft tokens crash qwen4exp
    # the StyleTune card's sampler: no DRY or repetition penalty against the retrained lm_head
    smp = p["sampling"]
    assert (smp["temperature"], smp["min_p"], smp["presence_penalty"], smp["repetition_penalty"]) == (1.0, 0.10, 0.25, 1.0)
    assert "dry_multiplier" not in smp
    # a llama.cpp preset without slots, spec_n or lora keeps one slot, no shared pool, 2 draft tokens from its heads,
    # 3 from a drafter
    plain = {k: v for k, v in p.items() if k not in ("slots", "spec_n", "lora")}
    other = SM._llama_cmd(plain, {"model": "/m"}, 131072, True)
    assert other[other.index("-np") + 1] == "1" and "-kvu" not in other and "--lora" not in other
    assert other[other.index("-c") + 1] == "131072"  # one slot: the pool is the story's window
    assert other[other.index("--spec-draft-n-max") + 1] == "2"
    drafted = SM._llama_cmd(dict(plain, mtp="draft"), {"model": "/m", "draft": "/d"}, 131072, True)
    assert drafted[drafted.index("--spec-draft-n-max") + 1] == "3"


def test_llama_slots_keep_the_story_in_slot_zero(nb, monkeypatch):
    LLM = nb["LLM"]
    llm = nb["LLM_CLIENT"]
    monkeypatch.setattr(llm.servers, "preset", lambda: nb["PRESETS"][RP])
    assert llm.slot() == 0  # no lane: the story's
    with llm.lane(LLM.ASKED):
        assert llm.slot() == 1
    with llm.lane(LLM.BACKGROUND):
        assert [llm.slot() for _ in range(4)] in ([2, 3, 2, 3], [3, 2, 3, 2])
        # a side task that resends the story's history shares slot 0's cache instead of a second copy in the pool
        long = [{"role": "system", "content": "x" * 3 * LLM.SLOT0_FROM}, {"role": "user", "content": "check"}]
        assert llm.slot(long) == 0 and llm.slot([{"role": "user", "content": "short"}]) in (2, 3)
    with llm.lane(LLM.ASKED):
        assert llm.slot(long) == 0
    monkeypatch.setattr(llm.servers, "preset", lambda: dict(nb["PRESETS"][RP], slots=None))
    with llm.lane(LLM.BACKGROUND):
        assert llm.slot() is None  # one slot: llama.cpp picks
    monkeypatch.setattr(llm.servers, "preset", lambda: nb["PRESETS"][OBL])
    assert llm.slot() is None


def test_qwen4_download_takes_only_what_vllm_reads_and_marks_it(nb, tmp_path, monkeypatch):
    SM, CFG, Sys, P = nb["ServerManager"], nb["CFG"], nb["Sys"], nb["PRESETS"]
    p = P[OBL]
    import fnmatch
    files = ["README.md", ".gitattributes", "chat_template.jinja", "config.json", "configuration.json",
             "encoding_qwen4.py", "model-00001-of-00019.safetensors", "model.safetensors.index.json",
             "processing_qwen4.py", "tiktoken.model", "tokenization_qwen4.py", "tokenizer-compat/tokenizer.json",
             "tokenizer-compat/chat_template.jinja", "tokenizer_config.json"]
    got = [f for f in files if any(fnmatch.fnmatch(f, a) for a in p["allow"])]
    assert "README.md" not in got and ".gitattributes" not in got
    assert {"chat_template.jinja", "model-00001-of-00019.safetensors", "tiktoken.model", "encoding_qwen4.py"} <= set(got)
    monkeypatch.setattr(CFG, "MODEL_DIR", tmp_path)
    ran = []
    monkeypatch.setattr(Sys, "run_live", lambda cmd, title, log=None: ran.append(cmd) or 0)
    m = SM.__new__(SM)
    (tmp_path / p["repo"].replace("/", "__") / p["revision"][:12]).mkdir(parents=True)  # what snapshot_download makes
    path = m.fetch(p["repo"], p["revision"], allow=p["allow"])
    assert "allow_patterns=['model-*.safetensors'" in ran[0] and "snapshot_download" in ran[0]
    m.fetch(p["repo"], p["revision"], allow=p["allow"])
    assert len(ran) == 1  # marker: not downloaded again
    m.fetch(p["repo"], p["revision"])
    assert len(ran) == 2  # the whole repo is another download
    # config_patch (no preset uses it now): every patch starts from the downloaded config
    (path / "config.json").write_text(json.dumps({"model_type": "qwen4_moe", "text_config": {"model_type": "t", "n": 1}}))
    for _ in range(2):
        SM.patch_config(path, {"model_type": "x", "text_config": {"model_type": "x_text"}})
        assert json.loads((path / "config.json").read_text()) == {"model_type": "x", "text_config": {"model_type": "x_text", "n": 1}}
    assert json.loads((path / "config.orig.json").read_text())["model_type"] == "qwen4_moe"


def test_qwen4_vllm_start_merges_the_multilingual_fix_into_lm_head(nb, tmp_path, monkeypatch):
    SM, CFG, Sys, P = nb["SERVERS"], nb["CFG"], nb["Sys"], nb["PRESETS"]
    fetched, merged, launched = [], [], []
    monkeypatch.setattr(SM, "installed", lambda: True)
    monkeypatch.setattr(SM, "fetch", lambda repo, rev, fn=None, log=None, allow=None:
                        fetched.append((repo, rev, fn, allow)) or tmp_path / repo.replace("/", "__"))
    monkeypatch.setattr(SM, "merge_lm_head", lambda model, lora, tag, log=None: merged.append((model, lora, tag)))
    monkeypatch.setattr(SM, "_launch", lambda p, files, ctx, mtp: launched.append(files))
    monkeypatch.setattr(SM, "_watch", lambda *a: None)
    monkeypatch.setattr(SM, "stop", lambda keep_embed=False: None)
    SM.start(OBL, 1048576, mtp=True)
    lpf = P[RP]["lora"]  # the llama.cpp preset loads the GGUF copy of the same LoRA revision
    assert fetched[1] == (lpf[0], lpf[2], None, ("peft/*",))
    model, lora, tag = merged[0]
    assert model == launched[0]["model"] and lora == tmp_path / lpf[0].replace("/", "__") / "peft"
    assert tag == lpf[2] == "1ae19f23ff965c646e8b751315ee23dc52221f7a"  # v3.1
    # the merge itself runs with the vLLM venv's Python (torch); its script is written to the work folder
    ran = []
    monkeypatch.setattr(CFG, "WORK", tmp_path)
    monkeypatch.setattr(Sys, "run_live", lambda cmd, title, log=None: ran.append(cmd) or 0)
    nb["ServerManager"].merge_lm_head("/m", "/l", "abc")
    assert ran[0].startswith(f"{CFG.VENV}/bin/python -I ") and ran[0].endswith(" '/m' '/l' 'abc'")
    script = (tmp_path / "merge_lm_head.py").read_text()
    assert "lm_head.lora_A.weight" in script and ".lm_head.orig" in script and "os.replace" in script
    compile(script, "merge_lm_head.py", "exec")


def test_vllm_version_follows_the_driver(nb):
    CFG = nb["CFG"]
    # native Qwen4 is only in nightly builds: the wheel of one pinned main commit (CUDA 13.2); a venv with 0.34.0
    # from before no longer counts as installed
    assert CFG.VLLM_VERSIONS == {"cu132": "0.35.0rc1.dev371+gdf69cd933", "cu129": "0.32.0"}
    assert CFG.VLLM_COMMIT.startswith("df69cd933") and len(CFG.VLLM_COMMIT) == 40
    assert {ok.name for ok in CFG.VLLM_OKS} == {".install-ok-0.35.0rc1.dev371+gdf69cd933", ".install-ok-0.32.0"}


def test_llama_install_skips_github_api_and_checks_sha(nb):
    cmd = nb["ServerManager"].llama_install_cmd()
    assert "api.github.com" not in cmd
    for name, sha in nb["CFG"].LLAMA_ASSETS.items():
        assert f"releases/download/{nb['CFG'].LLAMA_TAG}/{name}" in cmd and f"echo '{sha}  {name}' | sha256sum -c -" in cmd


def test_tool_rounds_have_no_cap(engine, nb, fake):
    chat, _ = _story(nb, engine)
    calls = [{"tool_calls": [{"name": "fact_lookup", "arguments": json.dumps({"query": f"x{i}"})}]} for i in range(15)]
    fake["script"] += calls + [{"content": "Selesai setelah lima belas tool."}]
    engine.send(chat, "Cari terus.")
    wait_idle(engine, 60)
    last = engine.display(chat)["items"][-1]
    assert last["content"].startswith("Selesai") and not last.get("error"), last
    assert len(last["tools"]) >= 15


def test_identical_tool_calls_are_not_repeated_forever(engine, nb, fake):
    chat, _ = _story(nb, engine)
    call = {"tool_calls": [{"name": "fact_lookup", "arguments": json.dumps({"query": "sama"})}]}
    fake["script"] += [call] * 3 + [{"content": "Jawab dengan yang ada."}]
    engine.send(chat, "Cari.")
    wait_idle(engine, 60)
    tools = [m for m in nb["STORE"].path(chat) if m["role"] == "tool"][-3:]
    assert "already made 2 times" in tools[-1]["content"] and "already made" not in tools[0]["content"]
    assert engine.display(chat)["items"][-1]["content"].startswith("Jawab")


def test_failed_camoufox_start_does_not_break_chromium_fallback(nb, monkeypatch):
    """A Camoufox launch that fails after Playwright started used to leave Playwright's asyncio loop running on the
    browser thread: every later search then failed with "using Playwright Sync API inside the asyncio loop"."""
    import types
    import pytest
    sync_api = pytest.importorskip("playwright.sync_api")
    import asyncio
    import sys
    policy = asyncio.get_event_loop_policy()
    if sys.platform == "win32":  # marimo switches Windows to the selector loop, which cannot start subprocesses
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

    class BrokenCamoufox:
        def __init__(self, **kw):
            self.cm = sync_api.sync_playwright()

        def __enter__(self):
            self.cm.__enter__()
            raise RuntimeError("firefox would not start")

        def __exit__(self, *a):
            raise RuntimeError("cleanup failed too")  # worst case: the loop stays marked as running

    mod = types.ModuleType("camoufox.sync_api")
    mod.Camoufox = BrokenCamoufox
    monkeypatch.setitem(__import__("sys").modules, "camoufox", types.ModuleType("camoufox"))
    monkeypatch.setitem(__import__("sys").modules, "camoufox.sync_api", mod)
    web = nb["WebTools"]()
    try:
        for _ in range(2):
            res = json.loads(web.web_search("Odeonsplatz", engine="tidak-ada"))
            assert "asyncio loop" not in json.dumps(res), res
        assert "firefox would not start" in web.camoufox_failed[1], (web.camoufox_failed, res)
        web._run(web._close)
    finally:
        asyncio.set_event_loop_policy(policy)


def test_table_fields_accept_what_models_send(engine, nb):
    T, C = nb["TOOLS"], nb["CARDS"]
    chat = engine.new_chat("studio", "Studio tabel")
    res = json.loads(T.call(chat, None, "card_draft_update", json.dumps({"type": "world", "field": "name", "value": "M"}))[0])
    wid = res["card_id"]

    def put(field, value):
        out, failed, _ = T.call(chat, None, "card_draft_update", json.dumps({"type": "world", "card_id": wid,
                                                                          "field": field, "value": value}))
        return json.loads(out), C.get(wid)["data"][field]

    # a JSON string of rows (what the screenshot's model sent)
    rep, rows = put("stats", json.dumps([["energi", "Energi", 0, 100, 88, -2], ["lapar", "Lapar", 0, 100, 42, 4]]))
    assert rows == [["energi", "Energi", "0", "100", "88", "-2"], ["lapar", "Lapar", "0", "100", "42", "4"]] and rep["rows"] == 2
    # markdown table with a header and separator row
    _, rows = put("stats", "| key | label | min | max | awal | laju per jam |\n|---|---|---|---|---|---|\n| mandi | Mandi | 0 | 3 | 1 | |")
    assert rows == [["mandi", "Mandi", "0", "3", "1", ""]]
    # objects with the model's own key names
    _, rows = put("climate", [{"month": "11", "min": -1, "max": 6, "weather": ["berawan", "hujan"]}])
    assert rows == [["11", "-1", "6", "berawan, hujan"]]
    # CSV lines: the extra commas belong to the last column
    _, rows = put("climate", "12, -3, 3, salju, berawan")
    assert rows == [["12", "-3", "3", "salju, berawan"]]
    # a mapping for a two-column table
    _, rows = put("terms", {"Tach": "salam santai", "Kiez": "lingkungan"})
    assert rows == [["Tach", "salam santai"], ["Kiez", "lingkungan"]]
    rep, _ = put("terms", "|---|")
    assert "error" in rep
    defs = nb["WORLD"].stat_defs({"world": {"data": {"stats": "lapar, Lapar, 0, 100, 20, 4"}}})
    assert defs[0]["key"] == "lapar" and defs[0]["rate"] == 4.0  # a raw string never crashes the engine
    assert C.get(wid)["data"]["stats"][0][0] == "mandi"


def test_card_get_repairs_tables_stored_as_text(nb):
    C, S = nb["CARDS"], nb["STORE"]
    wid = C.save(None, "world", {"name": "Lama"})
    S.x("UPDATE cards SET data = ? WHERE id = ?", (json.dumps({"name": "Lama", "stats": '[["haus","Haus",0,100,10,5]]'}), wid))
    assert C.get(wid)["data"]["stats"] == [["haus", "Haus", "0", "100", "10", "5"]]


def test_studio_card_changes_reach_the_widget(engine, nb):
    T, C = nb["TOOLS"], nb["CARDS"]
    seen = []
    old = C.on_change
    C.on_change = seen.append
    try:
        chat = engine.new_chat("studio", "Studio NPC")
        res = json.loads(T.call(chat, None, "card_draft_update", json.dumps({"type": "character", "field": "backstory",
                                                                           "value": "Lahir di Wina"}))[0])
        cid = res["card_id"]
        assert cid in seen and "note" in res  # no name yet: the model is told
        gm = C.save(None, "gm", {"name": "GM uji"})
        res, failed, _ = T.call(chat, None, "card_draft_update", json.dumps({"type": "character", "card_id": gm,
                                                                           "field": "name", "value": "Otto"}))
        assert failed and "is of type gm" in res and C.get(gm)["name"] == "GM uji"
        lib = C.save(None, "character", {"name": "Frau Brunner"})
        T.call(chat, None, "card_draft_update", json.dumps({"type": "character", "card_id": lib, "field": "age", "value": "70"}))
        drafts = nb["STORE"].chat(chat)["settings"]["studio"]["drafts"]["character"]
        assert drafts == [cid, lib]
        world = C.save(None, "world", {"name": "W"})
        seen.clear()
        C.lore_save(world, "Kiez", "lingkungan")
        C.timeline_save(world, "2026-11-01 08:00", "Mulai")
        assert seen == [world, world]
    finally:
        C.on_change = old


def test_widget_refreshes_library_after_card_change(nb):
    import time as _t
    app = nb["CHAT_APP"]
    app.w.library = app.library_info()
    cid = nb["CARDS"].save(None, "character", {"name": "Weber Widget"})
    for _ in range(60):
        if any(c["id"] == cid for c in app.w.library["cards"]):
            break
        _t.sleep(0.05)
    assert any(c["id"] == cid for c in app.w.library["cards"])


def test_tool_calls_refresh_widget(nb, engine):
    import time as _t
    app = nb["CHAT_APP"]
    rev = app.w.rev
    chat = engine.new_chat("chat", "memori")
    nb["TOOLS"].call(chat, None, "memory_save", json.dumps({"text": "Pemain suka kopi tubruk.", "scope": "user"}))
    for _ in range(60):
        if app.w.rev > rev:
            break
        _t.sleep(0.05)
    assert app.w.rev > rev


def test_dates_in_model_formats(nb):
    P = nb["TXT"].parse_datetime
    want = "2026-11-01 07:30"
    for s in ["2026-11-01 07:30", "2026-11-01T07:30:00", "01.11.2026 07:30", "1 November 2026 pukul 07.30",
              "Minggu, 1 November 2026, 07:30", "1. November 2026, um 7:30 Uhr", "1 Nov 2026 07:30"]:
        assert P(s) and P(s).strftime("%Y-%m-%d %H:%M") == want, s
    assert P("1 Desember 1916").strftime("%Y-%m-%d %H:%M") == "1916-12-01 00:00"
    assert P("besok pagi") is None and P("") is None


def test_scenario_card_from_studio_is_readable(engine, nb):
    T, C = nb["TOOLS"], nb["CARDS"]
    chat = engine.new_chat("studio", "Studio skenario")

    def put(field, value, cid=None):
        args = {"type": "scenario", "field": field, "value": value}
        if cid:
            args["card_id"] = cid
        out, failed, _ = T.call(chat, None, "card_draft_update", json.dumps(args))
        return json.loads(out)

    sid = put("title", "The Haircut")["card_id"]
    rep = put("start_time", "Minggu, 1 November 2026, 07:30", sid)
    assert "error" not in rep and C.get(sid)["data"]["start_time"] == "2026-11-01 07:30"
    rep = put("start_time", "pagi hari pertama", sid)
    assert "error" in rep and "YYYY-MM-DD" in rep["error"]
    put("start_time", "2026-11-01 07:30", sid)
    style = C.save(None, "style", {"name": "Gaya uji"})
    T.call(chat, None, "card_draft_update", json.dumps({"type": "style", "card_id": style, "field": "pov", "value": "ORANG KETIGA"}))
    assert C.get(style)["data"]["pov"] == "orang ketiga"  # matched to the option, so the form shows it
    out, _, _ = T.call(chat, None, "card_draft_update", json.dumps({"type": "style", "card_id": style, "field": "pov",
                                                                  "value": "campuran"}))
    assert "Options" in json.loads(out)["note"] and C.get(style)["data"]["pov"] == "campuran"
    put("start_stats", [{"key": "lapar", "nilai": 42}], sid)
    card = C.get(sid)
    assert card["data"]["start_stats"] == [["lapar", "42"]]
    assert nb["WORLD"].start_time({"scenario": card}).strftime("%Y-%m-%d %H:%M") == "2026-11-01 07:30"
    drafts = nb["STORE"].chat(chat)["settings"]["studio"]["drafts"]
    assert drafts["scenario"] == sid


def test_compaction_progress_and_clean_cancel(engine, nb, fake):
    import threading as _th
    eng = engine
    chat, _ = _story(nb, eng)
    for i in range(5):
        eng.send(chat, f"giliran {i}")
        wait_idle(eng)
    comp, S = eng.compactor, nb["STORE"]
    path = S.path(chat)
    tools = nb["TOOLS"].specs(nb["PROMPT"].ctx(chat))
    comp.cancel.clear()  # every send sets it (it stops a running idle compaction)
    # progress lines while the model writes
    seen = []
    text = comp.summarize(chat, path, 0, len(path) - 1, 4096, 0, tools, comp.progress(seen.append, "Summarizing…", 4096))
    assert text and "## Core" in text
    cb = comp.progress(seen.append, "Summarizing…", 4096)
    cb({"reasoning": "x" * 700, "content": "y" * 3500})
    assert seen[-1] == "Summarizing… thinking ≈200 · writing ≈1,000 / 4,096 tokens"
    # a cancelled summary is never stored as if it were complete
    comp.cancel.set()
    try:
        assert comp.summarize(chat, path, 0, len(path) - 1, 4096, 0, tools) is None
    finally:
        comp.cancel.clear()
    # compaction runs one at a time
    assert comp.lock.acquire(timeout=1)
    got = []
    t = _th.Thread(target=lambda: got.append(comp.maybe(chat, tools, nb["TOOLS"], force=True, clear_cancel=False)))
    t.start()
    t.join(0.5)
    assert t.is_alive() and not got  # waits for the lock
    comp.cancel.set()  # the waiting run starts after the lock is freed and stops right away when cancelled
    comp.lock.release()
    t.join(30)
    assert not t.is_alive()
    comp.cancel.clear()
    before = S.q("SELECT COUNT(*) AS n FROM summaries WHERE chat_id = ?", (chat,))[0]["n"]
    assert before == 0  # nothing half-written was stored


# ---------- regressions from the code review ----------

def test_saved_database_loads_back(nb, tmp_path):
    S = nb["STORE"]
    cid = S.new_chat("simpan-muat")
    S.add_message(cid, None, "user", "isi untuk diuji")
    data = S.export_bytes()  # the live DB runs in WAL mode
    before = S.q("SELECT COUNT(*) AS n FROM messages")[0]["n"]
    S.import_bytes(data)
    assert S.q("SELECT COUNT(*) AS n FROM messages")[0]["n"] == before
    assert S.file.with_name(S.file.name + ".before-import").exists()
    import pytest
    with pytest.raises(ValueError):
        S.import_bytes(b"bukan database sama sekali" * 100)
    assert S.q("SELECT COUNT(*) AS n FROM messages")[0]["n"] == before  # a bad file changes nothing


def test_import_refused_while_a_reply_is_written(engine, nb):
    import pytest
    S = nb["STORE"]
    data = S.export_bytes()
    engine.busy = True
    try:
        with pytest.raises(RuntimeError):
            S.import_bytes(data)
    finally:
        engine.busy = False
    assert not engine.importing


def test_turn_note_is_kept_in_tool_rounds(engine, nb, fake):
    chat, _ = _story(nb, engine)
    fake["script"] += [{"tool_calls": [{"name": "world_advance", "arguments": json.dumps({"minutes": 5})}]},
                       {"content": "Lotte tersenyum."}]
    n0 = len(fake["log"])
    engine.send(chat, "Aku duduk.")
    wait_idle(engine)
    reqs = [b for b in fake["log"][n0:] if any(m.get("role") == "tool" for m in b["messages"])]
    assert reqs, "no request after the tool call"
    user = [m for m in reqs[0]["messages"] if m["role"] == "user"][-1]
    assert "System note for this turn" in json.dumps(user, ensure_ascii=False)


def test_turn_writes_under_its_own_head(engine, nb, fake):
    import threading as _th
    chat, _ = _story(nb, engine)
    S = nb["STORE"]
    engine.send(chat, "Pertama.")
    wait_idle(engine)
    other = S.chat(chat)["head_id"]
    words = "satu dua tiga empat lima enam tujuh delapan sembilan sepuluh sebelas duabelas".split()
    fake["script"].append({"content": " ".join(f"Jawaban lambat bagian {words[i % 12]}." for i in range(30)), "slow": 0.05})
    engine.send(chat, "Kedua.")
    time.sleep(0.4)
    uid = [m for m in S.path(chat) if m["role"] == "user"][-1]["id"]
    S.set_head(chat, other)  # the UI moves the branch while the reply streams
    wait_idle(engine, 60)
    reply = [m for m in S.q("SELECT * FROM messages WHERE chat_id = ? AND role = 'assistant' ORDER BY id DESC LIMIT 1", (chat,))][0]
    assert reply["parent_id"] == uid and reply["content"].startswith("Jawaban lambat")


def test_reroll_while_busy_does_not_move_the_head(engine, nb):
    chat, _ = _story(nb, engine)
    engine.send(chat, "Halo.")
    wait_idle(engine)
    S = nb["STORE"]
    head = S.chat(chat)["head_id"]
    engine.busy = True
    try:
        engine.reroll(chat, head)
    finally:
        engine.busy = False
    assert S.chat(chat)["head_id"] == head


def test_stream_error_is_shown_once(engine, nb, fake):
    chat = engine.new_chat("chat", "galat")
    fake["script"].append({"stream_error": "CUDA out of memory"})
    engine.send(chat, "Halo")
    wait_idle(engine)
    items = engine.display(chat)["items"]
    bots = [i for i in items if i["kind"] == "bot"]
    assert len(bots) == 1
    msgs = [m for m in nb["STORE"].path(chat) if m["role"] == "assistant"]
    assert len(msgs) == 1 and "CUDA out of memory" in (msgs[0]["meta"].get("error") or "")


def test_status_list_fields(engine, nb):
    chat, _ = _story(nb, engine)
    W, S = nb["WORLD"], nb["STORE"]
    head = S.chat(chat)["head_id"]
    W.status_update(chat, head, "Lotte Braun", {"inventory": {"add": "pisau"}})
    W.status_update(chat, head, "Lotte Braun", {"inventory": {"add": "perisai"}})
    W.status_update(chat, head, "Lotte Braun", {"inventory": {"remove": "pisau"}})
    st = W.state(chat, S.path_ids(chat))["status"]["Lotte Braun"]
    assert st["inventory"] == ["perisai"]
    import pytest
    with pytest.raises(ValueError):  # nothing is applied when one change is bad
        W.status_update(chat, head, "player", {"lapar": 5, "energi": "banyak"})
    assert W.state(chat, S.path_ids(chat))["stats"][0]["value"] == 20


def test_card_delete_and_memory_undo_with_reused_ids(nb):
    C, M, S = nb["CARDS"], nb["MEM"], nb["STORE"]
    w = C.save(None, "world", {"name": "Hapus aku"})
    M.fact_save("Fakta milik dunia lama", "", "", w, 0.8)
    C.delete(w)
    assert not S.q("SELECT * FROM facts WHERE world_card_id = ?", (w,))
    ctx = {"chat_id": None, "story_id": None, "card_ids": []}
    a = M.save("Memory A unik untuk undo", "user", ctx)["saved"]
    log_a = S.one("SELECT id FROM memory_log WHERE memory_id = ? AND action = 'save'", (a,))["id"]
    M.forget(a, ctx)
    b = M.save("Memory B yang lain sama sekali", "user", ctx)["saved"]
    assert not M.undo(log_a)  # would have deleted B (same id)
    assert S.one("SELECT text FROM memories WHERE id = ?", (b,))["text"].startswith("Memory B")


def test_cancelled_background_fact_check_is_redone(engine, nb, fake):
    chat, _ = _story(nb, engine)
    engine.send(chat, "Halo.")
    wait_idle(engine)
    mid = nb["STORE"].chat(chat)["head_id"]
    engine.bg_cancel.set()
    try:
        engine.fact_jobs.clear()
        assert engine._fact_check(chat, mid, False) == []
        assert engine.fact_jobs and engine.fact_jobs[0] == (chat, mid)
        assert not nb["STORE"].msg(mid)["meta"].get("fact_checked")
    finally:
        engine.bg_cancel.clear()
        engine.fact_jobs.clear()


def test_json_and_ranges_never_raise(engine):
    assert engine._json('{"a": 1} lalu {x}') == {"a": 1}
    assert engine._json("tidak ada json {x}") is None
    assert engine._range("6-3", (1, 2)) == (3, 6)


def test_card_imports_odd_files(nb):
    import base64 as _b64
    import struct
    import zlib
    import pytest
    C = nb["CARDS"]
    st = {"spec": "chara_card_v2", "data": {"name": 7, "first_mes": "Halo {{user}}, aku {{char}}.",
                                             "character_book": {"entries": [{"keys": "naga, api", "content": "{{char}} takut naga"}]}}}
    cid = C.import_any(b"\xef\xbb\xbf" + json.dumps(st).encode())  # UTF-8 BOM, numeric name, keys as a string
    card = C.get(cid)
    assert card["name"] == "7" and card["data"]["greetings"][0] == "Halo {{user}}, aku 7."
    assert C.lore(cid)[0]["keys"] == "naga, api" and C.lore(cid)[0]["text"] == "7 takut naga"
    with pytest.raises(ValueError):
        C.import_any(b"[1, 2]")

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    bomb = zlib.compress(b"A" * (80 * 1024 * 1024))
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"zTXt", b"chara\x00\x00" + bomb) + chunk(b"IEND", b"")
    with pytest.raises(ValueError):
        C.import_any(png)
    good = _b64.b64encode(json.dumps({"data": {"name": "Zia"}}).encode())
    png2 = b"\x89PNG\r\n\x1a\n" + chunk(b"iTXt", b"chara\x00\x01\x00\x00\x00" + zlib.compress(good)) + chunk(b"IEND", b"")
    assert C.get(C.import_any(png2))["name"] == "Zia"


def test_thinking_level_fallback(nb):
    tk, P = nb["thinking_kwargs"], nb["PRESETS"]
    qwen = next(p for p in P.values() if p["family"] == "qwen" and "off" in p["thinking"])
    gemma = dict(qwen, family="gemma", thinking=("off", "on"))  # no Gemma preset left; the code path stays
    assert tk(gemma, "high")["enable_thinking"] is True
    assert tk(qwen, "on")["reasoning_effort"] == "high"
    assert tk(qwen, "off")["enable_thinking"] is False
    assert tk(qwen, "off")["reasoning_effort"] == "off"  # vLLM's default effort would clash with enable_thinking=False


def test_stop_returns_queued_text(engine, nb, fake):
    chat = engine.new_chat("chat", "antrian")
    fake["script"].append({"content": "Lambat sekali. " * 40, "slow": 0.05})
    engine.send(chat, "pertama")
    time.sleep(0.3)
    engine.send(chat, "kedua yang diantrikan")
    engine.stop_now()
    wait_idle(engine, 30)
    assert any("kedua yang diantrikan" in str(p) for p in engine.events.of("compose"))


def test_continued_chat_shows_every_summary(engine, nb):
    chat, _ = _story(nb, engine)
    S = nb["STORE"]
    head = S.chat(chat)["head_id"]
    for i in range(2):
        S.x("INSERT INTO summaries (chat_id, node_id, from_id, level, text, core, created) VALUES (?, ?, ?, 'chunk', ?, '', ?)",
            (chat, head, head, f"## Inti\nRingkasan {i}", time.time()))
    new = engine.continue_in_new_chat(chat)
    sums = [i for i in engine.display(new)["items"] if i["kind"] == "summary"]
    assert len(sums) == 2


def test_memory_and_story_book_follow_the_branch(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S, M, ST = nb["STORE"], nb["MEM"], nb["STORIES"]
    engine.send(chat, "Aku duduk.")
    wait_idle(engine)
    first = S.chat(chat)["head_id"]
    sid = S.chat(chat)["story_id"]
    fake["script"] += [{"tool_calls": [{"name": "memory_save", "arguments": json.dumps({"text": "Lotte menyembunyikan surat merah", "scope": "story"})},
                                       {"name": "canon_set", "arguments": json.dumps({"section": "Rahasia", "text": "Surat merah di laci"})}]},
                       {"content": "Lotte menyimpan sesuatu."}]
    engine.reroll(chat, first)  # second answer on a sibling branch writes the memory and the story book
    wait_idle(engine)
    ctx = M.ctx_of(chat)
    assert any("surat merah" in r["text"] for r in M.search("surat merah Lotte", ctx, kinds=("fact",)))
    assert "Surat merah" in ST.canon_text(sid, visible=S.visible_ids(chat))
    engine.swipe(chat, S.chat(chat)["head_id"], -1)  # back to the first answer: none of it happened here
    ctx = M.ctx_of(chat)
    assert not any("surat merah" in r["text"] for r in M.search("surat merah Lotte", ctx, kinds=("fact",)))
    assert "Surat merah" not in ST.canon_text(sid, visible=S.visible_ids(chat))
    # a second chat of the same story does not see it either; a continued chat does
    other = engine.new_chat("rp", "jalan lain", sid)
    assert "Surat merah" not in ST.canon_text(sid, visible=S.visible_ids(other))
    engine.swipe(chat, S.chat(chat)["head_id"], 1)
    cont = engine.continue_in_new_chat(chat)
    assert "Surat merah" in ST.canon_text(sid, visible=S.visible_ids(cont))
    assert any("surat merah" in r["text"] for r in M.search("surat merah Lotte", M.ctx_of(cont), kinds=("fact",)))


def test_memory_forget_and_update_on_a_branch(engine, nb):
    chat, _ = _story(nb, engine)
    S, M = nb["STORE"], nb["MEM"]
    engine.send(chat, "Satu.")
    wait_idle(engine)
    a = S.chat(chat)["head_id"]
    ctx = M.ctx_of(chat)
    mid = M.save("Kunci gudang ada di bawah pot", "story", ctx, message_id=a)["saved"]
    engine.send(chat, "Dua.")
    wait_idle(engine)
    b = S.chat(chat)["head_id"]
    M.update(mid, "Kunci gudang dipindah ke saku Lotte", M.ctx_of(chat), message_id=b)
    assert M.search("kunci gudang", M.ctx_of(chat))[0]["text"].startswith("Kunci gudang dipindah")
    S.set_head(chat, a)  # before the update: the old text
    assert M.search("kunci gudang", M.ctx_of(chat))[0]["text"].startswith("Kunci gudang ada")
    S.set_head(chat, b)
    M.forget(mid, M.ctx_of(chat), message_id=b)
    assert not M.search("kunci gudang", M.ctx_of(chat))
    S.set_head(chat, a)
    assert M.search("kunci gudang", M.ctx_of(chat))


def test_character_memory_tell_and_presence(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S, T, K, P = nb["STORE"], nb["TOOLS"], nb["KNOW"], nb["PROMPT"]
    C = nb["CARDS"]
    sid = S.chat(chat)["story_id"]
    otto = C.save(None, "character", {"name": "Otto Kranz", "aliases": ["Otto"]})
    nb["STORIES"].attach(sid, otto, "character")
    engine.send(chat, "Halo.")
    wait_idle(engine)
    head = S.chat(chat)["head_id"]
    T.call(chat, head, "tell", json.dumps({"from": "Lotte", "to": ["Otto"], "text": "Pemilik flat akan menaikkan sewa",
                                           "truthful": False}))
    T.call(chat, head, "world_event", json.dumps({"text": "Lotte melihat pemain mengambil kunci", "known_to": ["Lotte", "player"]}))
    T.call(chat, head, "knowledge_add", json.dumps({"who": ["Raka"], "text": "Lotte punya adik di Hamburg", "source": "diberi tahu",
                                                   "from": "Lotte"}))
    otto_k = K.of(chat, "Otto Kranz")
    assert otto_k and otto_k[0]["truth"] == "keliru" and otto_k[0]["source_who"] == "Lotte Braun"
    assert any("kunci" in r["text"] for r in K.of(chat, "Lotte Braun"))
    assert any("Hamburg" in r["text"] for r in K.of(chat, "player"))  # the persona's name is the player
    # presence comes from location, not from being named
    W = nb["WORLD"]
    W.status_update(chat, head, "player", {"location": "Dapur"})
    W.status_update(chat, head, "Otto Kranz", {"location": "Dapur"})
    W.status_update(chat, head, "Lotte Braun", {"location": "Kamar Lotte"})
    path = S.path(chat)
    note, _ = P.ephemeral(chat, path, "Aku membuka kulkas.")
    assert "Character in the scene, Otto Kranz" in note and "Character in the scene, Lotte Braun" not in note
    assert "KELIRU" in note and "menaikkan sewa" in note
    assert "Memories of the player character (Raka)" in note
    # another branch knows none of it
    S.set_head(chat, path[0]["id"])
    assert not K.of(chat, "Otto Kranz")


def test_secret_lore_is_labelled(engine, nb):
    chat, _ = _story(nb, engine)
    S, C, P = nb["STORE"], nb["CARDS"], nb["PROMPT"]
    world = nb["STORIES"].cards_of(S.chat(chat)["story_id"])["world"]["id"]
    C.lore_save(world, "Identitas Lotte", "Lotte sebenarnya agen", "agen", "rahasia", known_to="Lotte, Otto")
    note, _ = P.ephemeral(chat, S.path(chat), "Apa kamu agen?")
    assert "SECRET, known only to: Lotte, Otto" in note


def test_state_check_fills_in_what_the_model_forgot(engine, nb, fake, monkeypatch):
    monkeypatch.setenv("QCHAT_STATE_CHECK", "1")
    chat, _ = _story(nb, engine)
    S, W, K = nb["STORE"], nb["WORLD"], nb["KNOW"]
    S.chat_settings(chat, length="pendek")  # no paragraph fill-in request between the turn and the check
    t0 = W.state(chat, S.path_ids(chat))["time"]
    fake["script"] += [
        {"content": "Lotte menyodorkan roti. Kamu makan dengan lahap, lalu Lotte berbisik bahwa kunci gudang hilang."},
        {"tool_calls": [{"name": "status_update", "arguments": json.dumps({"subject": "player", "changes": {"lapar": -30}})},
                        {"name": "knowledge_add", "arguments": json.dumps({"who": ["player"], "text": "Kunci gudang hilang",
                                                                           "source": "diberi tahu", "from": "Lotte"})}]},
        {"content": "selesai"}]
    engine.send(chat, "Aku duduk di meja.")
    wait_idle(engine, 60)
    st = W.state(chat, S.path_ids(chat))
    assert next(s for s in st["stats"] if s["key"] == "lapar")["value"] < 20  # 20 start, minus 30, clamped at 0
    assert any("Kunci gudang" in r["text"] for r in K.of(chat, "player"))
    assert st["time"] > t0  # no world_advance in the turn: time moved by an estimate
    log = S.side_logs(chat, "state_check")[0]["data"]
    assert any(r.startswith("world_advance: perkiraan") for r in log["recorded"])


def test_schema_v2_fields(nb):
    C = nb["CARDS"]
    keys = lambda t: {f["key"] for f in C.schema(t)["fields"]}
    assert {"schedule", "skill_levels"} <= keys("character") and "skill_levels" in keys("persona")
    assert "locations" in keys("world") and {"state_check", "continuity_check"} <= keys("gm") and "keadaan" in keys("status")


def test_panel_shows_only_what_the_player_sees(engine, nb):
    chat, _ = _story(nb, engine, fmt="game")
    S, W = nb["STORE"], nb["WORLD"]
    head = S.chat(chat)["head_id"]
    W.status_update(chat, head, "player", {"location": "Dapur"})
    W.status_update(chat, head, "Lotte Braun", {"location": "Dapur", "mood": "gugup", "plan_now": "Kabur malam ini",
                                                 "knows": ["surat merah"]})
    W.status_update(chat, head, "Otto", {"location": "Stasiun", "mood": "marah"})
    p = engine.panels(chat)
    assert p["characters"]["Lotte Braun"] == {"mood": "gugup"}
    assert "Otto" not in p["characters"] and not p["characters_gm"]
    S.chat_settings(chat, gm_view=True)
    p = engine.panels(chat)
    assert p["characters_gm"]["Lotte Braun"]["plan_now"] == "Kabur malam ini" and "Otto" in p["characters_gm"]


def test_continuity_check_flags_and_strict_rewrites(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S, W, K, C = nb["STORE"], nb["WORLD"], nb["KNOW"], nb["CARDS"]
    S.chat_settings(chat, length="pendek")
    engine.send(chat, "Halo.")
    wait_idle(engine)
    head = S.chat(chat)["head_id"]
    W.status_update(chat, head, "player", {"location": "Dapur"})
    W.status_update(chat, head, "Lotte Braun", {"location": "Dapur"})
    K.add(chat, head, ["Lotte Braun"], "Raka suka kopi hitam")
    W.roll(chat, head, "membuka pintu macet", 0.3)
    data, _ = engine.continuity_data(chat, head)
    assert "Lotte Braun: location Dapur" in data and "Raka suka kopi hitam" in data
    # background mode only queues the job
    engine.continuity_jobs.clear()
    fake["script"].append({"content": "Lotte bilang kamu dulu tinggal di Wina."})
    engine.send(chat, "Lotte, ingat aku?")
    wait_idle(engine)
    assert engine.continuity_jobs
    mid = engine.continuity_jobs.pop(0)[1]
    fake["script"].append({"content": json.dumps({"issues": [{"kind": "pengetahuan", "who": "Lotte Braun",
                                                              "text": "tahu soal Wina", "fix": "Lotte tidak tahu"}]})})
    issues = engine._continuity_check(chat, mid, True)
    assert issues and issues[0]["kind"] == "pengetahuan"
    item = engine.display(chat)["items"][-1]
    assert item["continuity"][0]["who"] == "Lotte Braun"
    # strict mode writes the turn again with the correction
    gm = nb["STORIES"].cards_of(S.chat(chat)["story_id"])["gm"]
    C.set_field(gm["id"], "continuity_check", "ketat")
    nb["STORIES"].refresh_versions(S.chat(chat)["story_id"])
    fake["script"] += [{"content": "Lotte bilang kamu dulu tinggal di Wina."},
                       {"content": json.dumps({"issues": [{"kind": "pengetahuan", "who": "Lotte Braun", "text": "Wina",
                                                           "fix": "tidak tahu"}]})},
                       {"content": "Lotte menatapmu, mencoba mengingat."}]
    engine.send(chat, "Kita pernah bertemu?")
    wait_idle(engine, 60)
    last = engine.display(chat)["items"][-1]
    assert last["content"].startswith("Lotte menatapmu") and last["swipe"] == [2, 2]


def test_story_threads_with_deadlines(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S, T, P, TH = nb["STORE"], nb["TOOLS"], nb["PROMPT"], nb["THREADS"]
    engine.send(chat, "Halo.")
    wait_idle(engine)
    head = S.chat(chat)["head_id"]
    res, failed, _ = T.call(chat, head, "thread_open", json.dumps(
        {"kind": "janji temu", "title": "Bertemu Lotte di Odeonsplatz", "who": ["Lotte"], "due": "19 Desember 2026, 21:30"}))
    assert not failed, res
    tid = json.loads(res)["opened"]
    T.call(chat, head, "thread_open", json.dumps({"kind": "utang", "title": "Utang 20 euro ke Otto"}))
    note, _ = P.ephemeral(chat, S.path(chat), "Aku menunggu.")
    # the due meeting is shown; the unrelated debt only as a count
    assert "Story threads that are pressing or tied to the scene" in note and "Bertemu Lotte di Odeonsplatz" in note
    assert "Lotte Braun" in note and "Utang 20 euro" not in note and "+1 other open thread(s)" in note
    nb["WORLD"].advance(chat, head, 120, "uji")
    rows = TH.list(chat, now=nb["WORLD"].state(chat, S.path_ids(chat))["time"])
    assert rows[0]["id"] == tid and rows[0]["overdue"]
    note, _ = P.ephemeral(chat, S.path(chat), "Aku menunggu.")
    assert "OVERDUE" in note
    res, failed, _ = T.call(chat, head, "thread_close", json.dumps({"id": tid, "status": "gagal", "note": "tidak datang"}))
    assert not failed
    assert all(r["id"] != tid for r in TH.list(chat))
    # the world tick sees overdue threads
    tid2 = TH.open(chat, head, "janji temu", "Makan malam dengan Otto", due="2026-12-19 22:00")
    n0 = len(fake["log"])
    t0 = nb["WORLD"].state(chat, S.path_ids(chat))["time"]
    engine._tick(chat, t0, 240, "uji")
    sent = json.dumps(fake["log"][n0]["messages"][-1], ensure_ascii=False)
    assert "Makan malam dengan Otto" in sent and "went overdue" in sent
    # another branch does not have these threads
    S.set_head(chat, S.path(chat)[0]["id"])
    assert all(r["id"] not in (tid, tid2) for r in TH.list(chat, include_closed=True))


def test_dice_from_skill_and_condition(engine, nb):
    chat, _ = _story(nb, engine)
    S, T, C, W = nb["STORE"], nb["TOOLS"], nb["CARDS"], nb["WORLD"]
    cards = nb["STORIES"].cards_of(S.chat(chat)["story_id"])
    C.set_field(cards["persona"]["id"], "skill_levels", [["Bahasa Jerman", "55"], ["Memasak", "80"]])
    C.set_field(cards["character"][0]["id"], "skill_levels", "Berbohong, 70")
    nb["STORIES"].refresh_versions(S.chat(chat)["story_id"])
    p, why = T.roll_odds(chat, "player", "bahasa jerman", "sulit")
    assert abs(p - 0.35) < 1e-9 and why[0].startswith("Bahasa Jerman")
    p, _ = T.roll_odds(chat, "Lotte", "Berbohong", "mudah")
    assert abs(p - 0.9) < 1e-9
    p, why = T.roll_odds(chat, "player", "Panjat tebing", "sedang")
    assert abs(p - 0.4) < 1e-9 and "untrained" in why[0]
    head = S.chat(chat)["head_id"]
    W.status_update(chat, head, "player", {"injuries": {"add": "pergelangan terkilir"}, "energi": {"set": 10}})
    p, why = T.roll_odds(chat, "player", "Memasak", "sedang")
    assert abs(p - (0.8 - 0.05 - 0.15)) < 1e-9 and any("injuries" in w for w in why)
    W.status_update(chat, head, "Lotte Braun", {"keadaan": "pingsan"})
    assert T.roll_odds(chat, "Lotte", "Berbohong")[0] == 0.0
    res, failed, _ = T.call(chat, head, "roll", json.dumps({"event": "membujuk", "skill": "Bahasa Jerman", "difficulty": "sedang"}))
    assert not failed and "chance" in json.loads(res)["result"]


def test_schedule_travel_and_healing(engine, nb, fake, monkeypatch):
    chat, _ = _story(nb, engine)
    S, W, C, P = nb["STORE"], nb["WORLD"], nb["CARDS"], nb["PROMPT"]
    sid = S.chat(chat)["story_id"]
    cards = nb["STORIES"].cards_of(sid)
    lotte = cards["character"][0]["id"]
    C.set_field(lotte, "schedule", [["20-23", "Dapur", "memasak"], ["23-07", "Kamar Lotte", "tidur"]])
    C.set_field(cards["world"]["id"], "locations", "Dapur, Stasiun, 25")
    nb["STORIES"].refresh_versions(sid)
    head = S.chat(chat)["head_id"]  # world clock starts 2026-12-19 21:00
    W.status_update(chat, head, "player", {"location": "Dapur"})
    st = W.state(chat, S.path_ids(chat))
    where = W.with_schedule(st, nb["STORIES"].cards_of(sid))
    assert where["Lotte Braun"]["location"] == "Dapur" and where["Lotte Braun"]["location_from"] == "jadwal"
    note, _ = P.ephemeral(chat, S.path(chat), "Halo.")
    assert "Character in the scene, Lotte Braun" in note and "Travel times from Dapur: Stasiun 25 minutes" in note
    # a sighting is newer than the schedule
    W.status_update(chat, head, "Lotte Braun", {"location": "Balkon"})
    st = W.state(chat, S.path_ids(chat))
    assert W.with_schedule(st, nb["STORIES"].cards_of(sid))["Lotte Braun"]["location"] == "Balkon"
    assert W.travel_minutes(nb["STORIES"].cards_of(sid), "stasiun", "dapur") == 25
    # a trip without world_advance moves the clock by the travel time
    monkeypatch.setenv("QCHAT_STATE_CHECK", "1")
    S.chat_settings(chat, length="pendek")
    t0 = W.state(chat, S.path_ids(chat))["time"]
    fake["script"] += [{"tool_calls": [{"name": "status_update", "arguments": json.dumps({"subject": "player",
                                                                                          "changes": {"location": "Stasiun"}})}]},
                       {"content": "Kamu berjalan ke stasiun."}, {"content": "selesai"}]
    engine.send(chat, "Aku pergi ke stasiun.")
    wait_idle(engine, 60)
    t1 = W.state(chat, S.path_ids(chat))["time"]
    assert (t1 - t0).total_seconds() >= 25 * 60


def test_relationships_and_card_proposals(engine, nb, fake):
    chat, _ = _story(nb, engine, fmt="game")
    S, T, P = nb["STORE"], nb["TOOLS"], nb["PROMPT"]
    engine.send(chat, "Halo.")
    wait_idle(engine)
    head = S.chat(chat)["head_id"]
    T.call(chat, head, "relationship", json.dumps({"a": "Lotte", "b": "player", "delta": 12, "reason": "dibantu membawa belanjaan"}))
    T.call(chat, head, "relationship", json.dumps({"a": "Lotte", "b": "Raka", "delta": 15, "reason": "ditolong saat jatuh"}))
    sc = nb["RELATIONS"].scores(chat)[("Lotte Braun", "player")]
    assert sc["score"] == 27 and sc["last"] == "ditolong saat jatuh"
    assert engine.panels(chat)["relations"][0]["word"] == "close"
    nb["WORLD"].status_update(chat, head, "player", {"location": "Dapur"})
    nb["WORLD"].status_update(chat, head, "Lotte Braun", {"location": "Dapur"})
    note, _ = P.ephemeral(chat, S.path(chat), "Halo.")
    assert "toward the player: close (new: ditolong saat jatuh)" in note and "+27" not in note
    fake["script"].append({"content": json.dumps({"proposals": [
        {"card": "Lotte", "field": "relations", "value": [["Raka", "teman dekat", "sejak insiden tangga"]], "reason": "makin akrab"},
        {"card": "Nobody", "field": "age", "value": "30"}]})})
    pids = engine.propose_cards(chat)
    assert len(pids) == 1
    rows = engine.proposals(chat)
    assert rows[0]["card_name"] == "Lotte Braun" and rows[0]["status"] == "menunggu"
    assert engine.decide_proposal(chat, pids[0], True)
    lotte = nb["STORIES"].cards_of(S.chat(chat)["story_id"], latest=True)["character"][0]
    assert lotte["data"]["relations"][0][0] == "Raka"


def test_delete_chat_removes_tahap8_rows(engine, nb):
    chat, _ = _story(nb, engine)
    S = nb["STORE"]
    engine.send(chat, "Halo.")
    wait_idle(engine)
    head = S.chat(chat)["head_id"]
    nb["KNOW"].add(chat, head, ["Lotte Braun"], "Sesuatu")
    tid = nb["THREADS"].open(chat, head, "utang", "Utang")
    nb["THREADS"].close(chat, head, tid, "selesai")
    nb["RELATIONS"].change(chat, head, "Lotte Braun", "player", 5, "baik")
    nb["STORIES"].canon_set(S.chat(chat)["story_id"], "Bagian", "isi", chat, message_id=head)
    S.delete_chat(chat)
    for table in ("knowledge", "threads", "relations_log", "canon_log", "card_proposals"):
        assert not S.q(f"SELECT 1 AS x FROM {table} WHERE chat_id = ?", (chat,)), table
    assert not S.q("SELECT 1 AS x FROM thread_events WHERE thread_id = ?", (tid,))


def test_continue_on_an_older_turn_branches(engine, nb, fake):
    chat = engine.new_chat("chat", "lanjut lama")
    S = nb["STORE"]
    fake["script"].append({"content": "Jawaban pertama."})
    engine.send(chat, "Satu")
    wait_idle(engine)
    first = S.chat(chat)["head_id"]
    engine.send(chat, "Dua")
    wait_idle(engine)
    later = S.chat(chat)["head_id"]
    fake["script"].append({"content": "lalu tambahan."})
    engine.continue_msg(chat, first)
    wait_idle(engine)
    assert S.msg(first)["content"] == "Jawaban pertama."  # the old branch is untouched
    head = S.chat(chat)["head_id"]
    assert head != first and S.msg(head)["content"].startswith("Jawaban pertama.") and "tambahan" in S.msg(head)["content"]
    assert later in S.path_ids(chat, later)


def test_message_metadata_and_quant(nb, engine):
    q = nb["quant_of"]
    P = nb["PRESETS"]
    assert q(P[OBL]) == "FP8"
    assert q(next(p for n, p in P.items() if "Q8_0" in n)) == "Q8_0"
    chat = engine.new_chat("chat", "meta")
    engine.send(chat, "Halo")
    wait_idle(engine)
    stats = nb["STORE"].msg(nb["STORE"].chat(chat)["head_id"])["meta"]["stats"]
    assert "quant" in stats and "yarn" in stats and "seed" in stats


def test_chapters_end_compaction_pieces(engine, nb):
    comp = engine.compactor
    path = [{"id": i, "role": "user" if i % 2 == 0 else "assistant", "content": "x" * 3000, "reasoning": ""} for i in range(1, 41)]
    old = comp.CHUNK_TOKENS
    comp.CHUNK_TOKENS = 10_000
    try:
        plain = comp.chunks(path, 0, 39)
        marked = comp.chunks(path, 0, 39, chapters=[path[9]["id"]])  # a chapter starts at the user message path[9]
    finally:
        comp.CHUNK_TOKENS = old
    assert not any(b == 8 for _, b in plain)
    assert any(b == 8 for _, b in marked)  # the piece before the chapter ends right before it


def test_story_search_and_new_embeddings(engine, nb, monkeypatch):
    import os
    monkeypatch.setenv("QCHAT_EMBED_URL", os.environ["QCHAT_BASE_URL"].removesuffix("/v1"))
    chat, _ = _story(nb, engine)
    S, T, K, EMB = nb["STORE"], nb["TOOLS"], nb["KNOW"], nb["EMB"]
    engine.send(chat, "Halo.")
    wait_idle(engine)
    head = S.chat(chat)["head_id"]
    kid = K.add(chat, head, ["Lotte Braun"], "Lotte menyimpan kopi tubruk di lemari atas")[0]
    sid = S.chat(chat)["story_id"]
    nb["STORIES"].canon_set(sid, "Dapur", "Lemari atas berisi persediaan kopi", chat, message_id=head)
    EMB.backfill()
    for _ in range(300):
        got = {r["kind"] for r in S.q("SELECT DISTINCT kind FROM vectors")}
        if {"know", "canon", "card"} <= got:
            break
        time.sleep(0.05)
    assert {"know", "canon", "card"} <= got, got
    EMB.cache.clear()
    res, failed, _ = T.call(chat, head, "story_search", json.dumps({"query": "coffee"}))
    types = {r["type"] for r in json.loads(res)["results"]}
    assert not failed and "knowledge" in types, res
    assert K.relevant(chat, "Lotte Braun", "coffee")[0]["id"] == kid  # found by meaning (coffee ~ kopi)


def test_embedder_model_switch_rebuilds_vectors(nb):
    S, EMB, SV = nb["STORE"], nb["EMB"], nb["SERVERS"]
    S.x("INSERT OR REPLACE INTO vectors (kind, ref_id, dim, v) VALUES ('mem', 999999, 1, x'00')")
    S.meta_set("embed_model", "0.6B")
    old = SV.state.get("embed_model")
    SV.state["embed_model"] = "4B"
    try:
        EMB.check_model()
        assert not S.q("SELECT 1 AS x FROM vectors") and S.meta_get("embed_model") == "4B"
        assert SV.embed_spec()["dim"] == 2560 and SV.embed_spec()["vllm_util"] == "0.88"
    finally:
        SV.state["embed_model"] = old
        S.meta_set("embed_model", old or "0.6B")


def test_group_one_character_per_reply(engine, nb, fake):
    C, S = nb["CARDS"], nb["STORE"]
    lotte = C.save(None, "character", {"name": "Lotte Braun"})
    otto = C.save(None, "character", {"name": "Otto Kranz"})
    chat = engine.start_story({"character": [lotte, otto]})
    S.chat_settings(chat, group_mode="single", length="pendek")
    fake["script"] += [{"content": json.dumps({"next": "Lotte Braun"})}, {"content": "**Lotte Braun** Halo, kamu datang."},
                       {"content": json.dumps({"next": "Otto Kranz"})}, {"content": "**Otto Kranz** Hm. Telat."}]
    # with two characters the round ends after both spoke (each at most once): no third "who next" request
    n0 = len(fake["log"])
    engine.send(chat, "Aku masuk ke ruangan.")
    wait_idle(engine, 60)
    path = S.path(chat)
    bots = [m for m in path if m["role"] == "assistant"][-2:]
    assert bots[0]["content"].startswith("**Lotte Braun**") and bots[1]["content"].startswith("**Otto Kranz**")
    assert bots[1]["parent_id"] == bots[0]["id"]  # Otto answers after Lotte
    second = [b for b in fake["log"][n0:] if "This turn only Otto Kranz" in json.dumps(b["messages"], ensure_ascii=False)]
    assert second, "the second speaker's instruction did not reach the model"
    # a chosen speaker goes first
    S.chat_settings(chat, speaker="Otto Kranz")
    fake["script"] += [{"content": "**Otto Kranz** Aku duluan."}, {"content": json.dumps({"next": None})}]
    n1 = len(fake["log"])
    engine.send(chat, "Siapa yang bicara?")
    wait_idle(engine, 60)
    sent = [json.dumps(b["messages"][-1], ensure_ascii=False)[-160:] for b in fake["log"][n1:]]
    assert [m for m in S.path(chat) if m["role"] == "assistant"][-1]["content"].startswith("**Otto Kranz** Aku duluan"), sent
    assert not S.chat(chat)["settings"].get("speaker")


def test_concurrent_settings_and_card_saves_lose_nothing(engine, nb):
    import threading as _th
    S, C = nb["STORE"], nb["CARDS"]
    chat = engine.new_chat("chat", "balapan")
    cid = C.save(None, "character", {"name": "Balapan"})
    v0 = C.get(cid)["version"]
    errors = []

    def settings(i):
        try:
            for j in range(20):
                S.chat_settings(chat, **{f"k{i}_{j}": j})
        except Exception as e:  # noqa: BLE001
            errors.append(e)

    def card(i):
        try:
            for j in range(10):
                C.set_field(cid, f"f{i}_{j}", f"v{j}")
        except Exception as e:  # noqa: BLE001
            errors.append(e)

    threads = [_th.Thread(target=settings, args=(i,)) for i in range(8)] + [_th.Thread(target=card, args=(i,)) for i in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(60)
    assert not errors, errors
    s = S.chat(chat)["settings"]
    assert all(f"k{i}_{j}" in s for i in range(8) for j in range(20))  # no update dropped another's key
    data = C.get(cid)["data"]
    assert all(f"f{i}_{j}" in data for i in range(6) for j in range(10))
    versions = [r["version"] for r in C.versions(cid)]
    assert C.get(cid)["version"] == v0 + 60 and len(versions) == len(set(versions)) == v0 + 60


def test_old_browser_thread_stops_when_the_cell_runs_again(nb):
    import sys as _sys
    reg = _sys.modules["_qchat_runtime"]
    assert reg.web is nb["WEB"]
    old = nb["WebTools"]()
    assert old._run(lambda: 41 + 1) == 42  # the worker thread is running
    th = old.thread
    assert th.is_alive()
    closed = []
    old.cleanup = lambda: closed.append(True)  # stands in for the browser
    old.page = object()
    old.shutdown()  # what the cell does to the previous WebTools when it runs again
    th.join(5)
    assert not th.is_alive() and closed and old.page is None


def test_idle_compaction_failure_is_shown_and_backs_off(engine, nb, monkeypatch):
    chat = engine.new_chat("chat", "gagal compact")
    engine.send(chat, "Halo")
    wait_idle(engine)
    calls = []

    def boom(*a, **kw):
        calls.append(1)
        raise RuntimeError("Summary of messages 232–314 is empty")
    monkeypatch.setattr(engine.compactor, "maybe", boom)
    engine.active_chat = chat
    engine.last_used[chat] = int(nb["LLM_CLIENT"].max_context() * 0.8)
    engine.last_activity = time.time() - 600
    engine._idle_once()
    statuses = engine.events.of("status")
    assert calls and statuses[-1] == ""  # the status line is cleared after the failure
    assert any("Idle compaction failed" in t["text"] for t in engine.events.of("toast"))
    assert nb["STORE"].side_logs(chat, "compaction_error")
    engine._idle_once()
    assert len(calls) == 1  # no retry every 30 s


def test_summary_retries_with_thinking_on_and_fits_the_context(engine, nb, fake):
    chat, _ = _story(nb, engine)
    for i in range(3):
        engine.send(chat, f"giliran {i}")
        wait_idle(engine)
    comp, S = engine.compactor, nb["STORE"]
    comp.cancel.clear()
    path = S.path(chat)
    tools = nb["TOOLS"].specs(nb["PROMPT"].ctx(chat))
    fake["script"] += [{"reasoning": "mikir panjang sekali", "content": ""}, {"content": "## Inti\nRingkasan setelah ulang."}]
    n0 = len(fake["log"])
    text = comp.summarize(chat, path, 0, len(path) - 1, 4096, 2000, tools)
    assert text.startswith("## Inti")
    second = fake["log"][n0 + 1]
    assert second["chat_template_kwargs"] == fake["log"][n0]["chat_template_kwargs"]
    assert second["chat_template_kwargs"].get("enable_thinking") is not False
    # a small context: only the piece is sent, and max_tokens fits what is left
    fake["max_len"] = 3000
    nb["LLM_CLIENT"]._ctx_cache = {}
    try:
        fake["script"].append({"content": "## Inti\nKecil."})
        n1 = len(fake["log"])
        comp.summarize(chat, path, len(path) - 2, len(path) - 1, 4096, 2000, tools)
        req = fake["log"][n1]
        assert len(req["messages"]) <= 4 and req["max_tokens"] <= 3000
    finally:
        fake["max_len"] = 200_000
        nb["LLM_CLIENT"]._ctx_cache = {}


def test_state_check_saves_a_memory_the_model_forgot(engine, nb, fake, monkeypatch):
    monkeypatch.setenv("QCHAT_STATE_CHECK", "1")
    chat, _ = _story(nb, engine)
    S = nb["STORE"]
    S.chat_settings(chat, length="pendek")
    fake["script"] += [
        {"content": "Lotte menyodorkan roti. Dia cerita pelan kalau dia sebenarnya anak kepala desa yang kabur dari rumah."},
        {"tool_calls": [{"name": "memory_save", "arguments": json.dumps({"text": "Lotte anak kepala desa yang kabur",
                                                                         "scope": "story", "importance": 0.9})}]},
        {"content": "selesai"}]
    engine.send(chat, "Aku duduk di meja.")
    wait_idle(engine, 60)
    rows = S.q("SELECT text FROM memories WHERE text LIKE '%kepala desa%'")
    assert rows, "the state check saved the memory"
    note = json.dumps(next(b for b in fake["log"] if "Aku duduk di meja" in json.dumps(b["messages"][-1]))["messages"][-1])
    assert "world_advance" in note and "memory_save" in note and "BEFORE the narration" in note
    for name in ("status_update", "roll", "world_event", "canon_set", "memory_update", "story_search", "card_read",
                 "fact_lookup", "web_search"):
        assert name in note, name


def _start_files(nb, monkeypatch, name):
    SM = nb["SERVERS"]
    monkeypatch.setattr(SM, "state", dict(SM.state))
    fetched, launched = [], []
    monkeypatch.setattr(SM, "installed", lambda: True)
    monkeypatch.setattr(SM, "fetch", lambda repo, rev, fn=None, log=None, allow=None:
                        fetched.append((repo, fn, allow)) or nb["Path"](f"/f/{repo}/{fn or ''}"))
    monkeypatch.setattr(SM, "merge_lm_head", lambda *a, **k: None)
    monkeypatch.setattr(SM, "_launch", lambda p, files, ctx, mtp: launched.append(files))
    monkeypatch.setattr(SM, "_watch", lambda *a: None)
    monkeypatch.setattr(SM, "stop", lambda keep_embed=False: None)
    SM.start(name, 262144, mtp=True)
    return fetched, launched[0]


def test_atomicchat_fp8_loads_from_its_fp8_folder(nb, monkeypatch):
    p = nb["PRESETS"][ATOM]
    fetched, files = _start_files(nb, monkeypatch, ATOM)
    assert all(a.startswith("fp8/") for a in fetched[0][2])  # only the FP8 checkpoint, not the GGUFs or BF16
    assert str(files["model"]).replace("\\", "/").endswith("AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF/fp8")
    assert p["lm_lora"] and p["mtp"] == "heads" and len(p["revision"]) == 40


def test_split_gguf_downloads_every_shard_and_opens_the_first(nb, monkeypatch):
    fetched, files = _start_files(nb, monkeypatch, RPU)
    names = [fn for _, fn, _ in fetched]
    assert [n for n in names if "Q8_0-0000" in n] == [f"Qwen4-35B-A3B-RP-Uncensored-Q8_0-0000{i}-of-00003.gguf" for i in (1, 2, 3)]
    assert str(files["model"]).endswith("Q8_0-00001-of-00003.gguf")
    assert str(files["draft"]).endswith("draft-Qwen4-35B-A3B-RP-Uncensored-4bit.gguf") and "lora" not in files
    cmd = nb["SERVERS"]._llama_cmd(nb["PRESETS"][RPU], files, 262144, True)
    assert "-md" in cmd and cmd[cmd.index("--spec-draft-n-max") + 1] == "1"


def test_hauhaucs_q8_k_p_uses_its_own_mtp_head_and_projector(nb, monkeypatch):
    fetched, files = _start_files(nb, monkeypatch, HAU)
    names = [fn for _, fn, _ in fetched]
    assert names[0] == "Qwen4-35B-A3B-Uncensored-HauhauCS-Balanced-Q8_K_P.gguf"
    assert "mmproj-Qwen4-35B-A3B-Uncensored-HauhauCS-Balanced-f16.gguf" in names
    assert "lora" not in files and "draft" not in files and all(r == "HauhauCS/Qwen4-35B-A3B-Uncensored-HauhauCS-Balanced"
                                                                 for r, _, _ in fetched)
    cmd = nb["SERVERS"]._llama_cmd(nb["PRESETS"][HAU], files, 262144, True)
    assert "--spec-type" in cmd and "-md" not in cmd and cmd[cmd.index("--spec-draft-n-max") + 1] == "1"
    assert "--mmproj" in cmd and "--lora" not in cmd and cmd[cmd.index("-np") + 1] == "4"


def test_dealignai_q8_uses_its_mtp_drafter_and_the_lpf_lora(nb, monkeypatch):
    fetched, files = _start_files(nb, monkeypatch, DEAL)
    names = [fn for _, fn, _ in fetched]
    assert names[0] == "Qwen4-35B-A3B-Q8_0.gguf" and "mtp-Qwen4-35B-A3B-Q8_0.gguf" in names
    assert "qwen4-35b-a3b-multilingual-fix.gguf" in names and files.get("mmproj")


def test_mistral5_thinking_is_a_request_field_at_max(nb, monkeypatch):
    tk, P = nb["thinking_kwargs"], nb["PRESETS"]
    p = P[M5H]
    assert tk(p, "xhigh") == {"reasoning_effort": "max"}  # the chat's top level is Qwen's name for it
    assert tk(p, "max") == {"reasoning_effort": "max"} and tk(p, "off") == {"reasoning_effort": "low"}
    assert tk(P[OBL], "max")["reasoning_effort"] == "xhigh"
    llm = nb["LLM_CLIENT"]
    monkeypatch.setattr(llm.servers, "preset", lambda: p)
    assert llm.think_fields({"reasoning_effort": "max"}) == {"reasoning_effort": "max"}  # no chat_template_kwargs
    assert llm.think_fields({"reasoning_effort": "max"}, tokenize=True) == {}
    monkeypatch.setattr(llm.servers, "preset", lambda: P[OBL])
    assert llm.think_fields({"reasoning_effort": "xhigh"}) == {"chat_template_kwargs": {"reasoning_effort": "xhigh"}}
    c = {"preset": p, "settings": {"thinking": "xhigh"}}
    assert nb["PROMPT"].think_budget(c) == 32000


def test_mistral5_runs_on_the_upstream_nightly_with_mistral_formats(nb, monkeypatch):
    SM, P, CFG = nb["SERVERS"], nb["PRESETS"], nb["CFG"]
    monkeypatch.setattr(SM, "gpu", lambda: (0, 0))
    for name in (M5H, M5U, M5K):
        p = P[name]
        SM.state["embed"] = False
        cmd = SM._vllm_cmd(p, {"model": "/m"}, 1048576, True)
        arg = lambda k: cmd[cmd.index(k) + 1]
        assert cmd[0].replace("\\", "/").endswith("vllm-mistral5/bin/vllm") and cmd[0] != str(CFG.VLLM_BIN)
        assert "--default-chat-template-kwargs" not in cmd  # Mistral's tokenizer refuses template kwargs
        assert arg("--tokenizer-mode") == "mistral" and arg("--config-format") == "mistral"
        assert arg("--load-format") == "mistral" and arg("--reasoning-parser") == "mistral"
        assert arg("--tool-call-parser") == "mistral" and arg("--kv-cache-dtype") == "auto"
        # vLLM's recipe: 3 MTP drafts, the default MoE backend, no more than 32 requests at once for a 1M KV cache
        assert json.loads(arg("--speculative-config")) == {"method": "mtp", "num_speculative_tokens": 3}
        assert "--moe-backend" not in cmd and "--compilation-config" not in cmd and not p.get("env")
        assert int(arg("--max-num-seqs")) <= 32
        assert "--hf-overrides" not in cmd and arg("--max-model-len") == "1048576"
        smp = p["sampling"]
        assert (smp["temperature"], smp["top_p"], smp["min_p"]) == (1.0, 1.0, 0.005)
    f = CFG.VLLM_FORKS["mistral5"]
    assert f["commit"].startswith("a6768a2ac") and f["vllm"].endswith("+ga6768a2ac") and not f.get("patches")
    sh = SM.fork_install_cmd("mistral5")
    assert f"'vllm=={f['vllm']}'" in sh and f"wheels.vllm.ai/{f['commit']}" in sh and "--reinstall-package vllm" in sh
    assert "--torch-backend=cu132" in sh and "patch -p1" not in sh and "b12x" not in sh and "apt-get" not in sh


def test_mistral5_moe_on_humming_with_a_driver_older_than_r595_on_sm12x(nb, monkeypatch):
    SM, P = nb["SERVERS"], nb["PRESETS"]
    SM.state["embed"] = False
    for gpu, humming in (((580, 12), True), ((595, 12), False), ((620, 12), False), ((580, 9), False), ((0, 0), False)):
        monkeypatch.setattr(SM, "gpu", lambda g=gpu: g)
        cmd = SM._vllm_cmd(P[M5H], {"model": "/m"}, 262144, True)
        assert (cmd[cmd.index("--moe-backend") + 1] == "humming") if humming else "--moe-backend" not in cmd, gpu
        assert ("--moe-backend" in SM._vllm_cmd(P[OBL], {"model": "/m"}, 262144, True)) is False
    monkeypatch.undo()  # the real gpu(), reading nvidia-smi's answer
    for out, want in (("580.95.05, 12.0\n", (580, 12)), ("620.73.04, 9.0", (620, 9)), ("", (0, 0)), ("N/A", (0, 0))):
        monkeypatch.setattr(nb["subprocess"], "run", lambda *a, o=out, **k: type("R", (), {"stdout": o})())
        assert SM.gpu() == want, out


def test_a_fork_with_patches_applies_them_after_the_wheel(nb, monkeypatch):
    SM, CFG = nb["SERVERS"], nb["CFG"]
    f = dict(CFG.VLLM_FORKS["mistral5"], patches=("o/recipe", "abc123", ("0001-a", "0002-b"), ("fi-1",)),
             flashinfer=("o/flashinfer", "def456"), extra="'runai-model-streamer>=0.17.1'")
    monkeypatch.setitem(CFG.VLLM_FORKS, "patched", f)
    sh = SM.fork_install_cmd("patched")
    for p_ in ("0001-a", "0002-b"):  # every patch fetched at the pinned revision, then applied in order with no fuzz
        assert f"huggingface.co/o/recipe/resolve/abc123/patches/{p_}.patch" in sh
    assert "/patches-b12x/fi-1.diff" in sh and sh.count("patch -p1 --fuzz=0") == 2
    assert "github.com/o/flashinfer/archive/def456.tar.gz" in sh and "runai-model-streamer" in sh
    assert sh.index("uv pip install") < sh.index("patch -p1") < sh.index('cp -r flashinfer/experimental/b12x')
    assert "command -v $T" in sh and "install -y git patch curl" in sh and sh.index("rm -rf $W") < sh.index("NV=$(")


def test_mistral5_start_installs_the_fork_before_the_download(nb, monkeypatch):
    SM = nb["SERVERS"]
    monkeypatch.setattr(SM, "state", dict(SM.state))  # start() names its preset there: not for the tests after this one
    order = []
    monkeypatch.setattr(SM, "installed", lambda: True)
    monkeypatch.setattr(SM, "install_fork", lambda name, log=None: order.append(("fork", name)))
    monkeypatch.setattr(SM, "fetch", lambda repo, rev, fn=None, log=None, allow=None:
                        order.append(("fetch", repo, allow)) or nb["Path"](f"/f/{repo}"))
    monkeypatch.setattr(SM, "_launch", lambda p, files, ctx, mtp: order.append(("launch",)))
    monkeypatch.setattr(SM, "_watch", lambda *a: None)
    monkeypatch.setattr(SM, "stop", lambda keep_embed=False: None)
    SM.start(M5U, 262144, mtp=True)
    assert order[0] == ("fork", "mistral5") and order[1][1] == "OpenUncensored/NemoChonk-Nano-95B-A7B-Uncensored"
    assert order[1][2] == ("consolidated*", "params.json", "tekken.json") and order[-1] == ("launch",)


def test_a_failed_fork_install_shows_its_log_in_the_error(nb, monkeypatch, tmp_path):
    SM, CFG, Sys = nb["SERVERS"], nb["CFG"], nb["Sys"]
    monkeypatch.setitem(CFG.VLLM_FORKS, "mistral5", dict(CFG.VLLM_FORKS["mistral5"], venv=tmp_path / "v"))

    def run(cmd, title, log=None, env=None, keep=30):
        log(title, "Resolving...\nerror: No solution found when resolving dependencies", 1)
        return 1
    monkeypatch.setattr(Sys, "run_live", staticmethod(run))
    with pytest.raises(RuntimeError) as e:
        SM.install_fork("mistral5", log=lambda *a: None)
    assert "No solution found" in str(e.value) and "fork-mistral5.log" in str(e.value)
    assert not list((tmp_path / "v").glob(".install-ok-*")) if (tmp_path / "v").exists() else True
    sh = SM.fork_install_cmd("mistral5")
    assert "tee " in sh
    assert sh.index("UV_HTTP_TIMEOUT=600") < sh.index("uv venv") and "UV_HTTP_RETRIES=10" in sh
    env = SM.fork_env({"PYTHONPATH": "/tmp/uv-venv/lib/python3.13/site-packages", "VIRTUAL_ENV": "/tmp/uv-venv",
                       "PATH": "/tmp/uv-venv/bin:/usr/local/bin:/usr/bin", "SOMETHING": "/tmp/uv-venv/lib",
                       "HF_TOKEN": "x", "CUDA_HOME": "/usr/local/cuda", "PYTHONUNBUFFERED": "1"})
    assert env == {"HF_TOKEN": "x", "CUDA_HOME": "/usr/local/cuda", "PATH": "/usr/local/bin:/usr/bin"}


def test_a_changed_fork_install_command_installs_again(nb, monkeypatch, tmp_path):
    SM, CFG, Sys = nb["SERVERS"], nb["CFG"], nb["Sys"]
    monkeypatch.setitem(CFG.VLLM_FORKS, "mistral5", dict(CFG.VLLM_FORKS["mistral5"], venv=tmp_path / "v"))
    (tmp_path / "v").mkdir()
    runs = []
    monkeypatch.setattr(Sys, "run_live", staticmethod(lambda cmd, title, log=None, env=None, keep=30: runs.append(cmd) or 0))
    SM.install_fork("mistral5", log=lambda *a: None)
    SM.install_fork("mistral5", log=lambda *a: None)  # same command: the marker stops it
    assert len(runs) == 1 and len(list((tmp_path / "v").glob(".install-ok-a6768a2ac6de-*"))) == 1
    real = SM.fork_install_cmd
    monkeypatch.setattr(SM, "fork_install_cmd", lambda name: real(name) + "; echo fixed")
    SM.install_fork("mistral5", log=lambda *a: None)  # a fixed command runs again over the old venv
    assert len(runs) == 2 and runs[1].endswith("echo fixed")


def test_a_preset_env_reaches_the_vllm_server(nb, monkeypatch, tmp_path):
    SM, CFG, P = nb["SERVERS"], nb["CFG"], nb["PRESETS"]
    seen = {}

    class _P:
        pid = 1

        def poll(self):
            return None
    monkeypatch.setattr(CFG, "LOG_DIR", tmp_path)
    monkeypatch.setattr(SM, "logf", {k: tmp_path / f"{k}.log" for k in ("vllm", "llama", "embed", "rerank")})
    monkeypatch.setattr(SM, "pid", {k: tmp_path / f"{k}.pid" for k in ("vllm", "llama", "embed", "rerank")})
    monkeypatch.setattr(SM, "_save", lambda: None)
    monkeypatch.setattr(nb["subprocess"], "Popen", lambda cmd, **kw: seen.update(kw.get("env") or {}) or _P())
    monkeypatch.setattr(SM, "state", dict(SM.state, embed=False))
    monkeypatch.setattr(SM, "gpu", lambda: (0, 0))  # nvidia-smi would go through the Popen above
    SM._launch(dict(P[M5U], env={"QCHAT_TEST_SWITCH": "1"}), {"model": "/m"}, 262144, True)
    assert seen.get("QCHAT_TEST_SWITCH") == "1" and "PYTHONPATH" not in seen
    root = seen["CUDA_PATH"]
    assert root.replace("\\", "/").endswith("vllm-mistral5/cuda") and seen["CUDA_HOME"] == root
    assert seen["PATH"].startswith(root + "/bin:")
    # the fork's CUDA has CCCL: DeepGEMM stays on (Mistral 5 pads its indexer heads only with it)
    assert "VLLM_USE_DEEP_GEMM" not in seen and "VLLM_MOE_USE_DEEP_GEMM" not in seen
    seen.clear()
    SM._launch(dict(P[M5U], vllm_fork=None), {"model": "/m"}, 262144, True)
    assert seen["VLLM_USE_DEEP_GEMM"] == "0" and seen["VLLM_MOE_USE_DEEP_GEMM"] == "0"
    sh = SM.fork_install_cmd("mistral5")
    assert '"13.99"' in sh and "cuda/std/cstdint" in sh and sh.index("ln -s $NV/$D") < sh.index("vllm --version")
    assert "CUDART_VERSION" in sh and "$C/bin/nvcc --version" in sh and "cuda_runtime.h" in sh
    assert "ln -sf $L $C/lib64/libcudart.so" in sh and sh.index("lib64/libcudart.so") < sh.index("vllm --version")
