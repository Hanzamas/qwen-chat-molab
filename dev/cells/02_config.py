_work = Path(os.environ.get("QCHAT_WORK", "/tmp/qwen-chat"))
_work.mkdir(parents=True, exist_ok=True)
_key_file = _work / "api_key"
if not _key_file.exists():
    _key_file.write_text(secrets.token_hex(16))

# Everything that pins a version lives here, so a run can be reproduced exactly.
CFG = SimpleNamespace(
    WORK=_work,
    DB_PATH=_work / "qwen_chat.sqlite",
    PORT=int(os.environ.get("QCHAT_PORT", "8000")),  # what the chat talks to (vLLM, or the llama.cpp proxy)
    LLAMA_PORT=int(os.environ.get("QCHAT_PORT", "8000")) + 2,
    EMBED_PORT=int(os.environ.get("QCHAT_PORT", "8000")) + 3,
    API_KEY=os.environ.get("QWEN_CHAT_API_KEY", _key_file.read_text().strip()),
    SERVED_NAME="qwen-chat",
    # QCHAT_BASE_URL points the chat at another OpenAI-compatible server (tests use a fake one).
    BASE_URL=os.environ.get("QCHAT_BASE_URL", ""),
    # Requests vLLM serves at once (the story reply, what the reader asked for, background work); it schedules them by
    # priority, so the story goes first. llama.cpp keeps one slot unless the preset sets slots (see _llama_cmd).
    PARALLEL=max(1, int(os.environ.get("QCHAT_PARALLEL", "4"))),
    VENV=Path.home() / "vllm-env",
    # vLLM per GPU driver: 0.34.0 is on PyPI for CUDA 13 only (driver 580+); older drivers keep 0.32.0, the last
    # release with a CUDA 12.9 wheel. install() picks one and sets VLLM_VERSION.
    VLLM_VERSIONS={"cu130": "0.34.0", "cu129": "0.32.0"},
    VLLM_VERSION="0.34.0",
    LLAMA_DIR=Path.home() / "llama.cpp",
    # b13024 (2026-12-06): has the qwen4exp MTP fixes (#33702 eh_proj, #33778 hidden norm, +6 pt draft acceptance).
    LLAMA_TAG="b13024",
    LLAMA_ASSETS={
        "llama-b13024-bin-ubuntu-cuda-13.5-x64.tar.gz":
            "bcb6c1956abc15b694744899d4e93e710612b306618e8a6003cc7eb2df7a7524",
        "cudart-llama-b13024-bin-ubuntu-cuda-13.5-x64.tar.gz":
            "63cd9d0b854cb1567f96db2c84f343be5f97c7c72f32fa1dc18c2a9518b5b7cf",
    },
    MODEL_DIR=Path.home() / "models",
    PIP_PINS={
        "camoufox[geoip]": "0.5.9",
        "huggingface_hub[hf_xet]": "2.4.0",
        "pypdf": "7.1.1",
        "pymupdf": "2.2",
        "python-docx": "1.2.0",
        "openpyxl": "3.1.5",
        "python-pptx": "1.0.2",
    },
    USER_AGENT="qwen-chat-molab/2.0 (marimo notebook)",
)
CFG.VLLM_BIN = CFG.VENV / "bin" / "vllm"
CFG.VLLM_OK = CFG.VENV / f".install-ok-{CFG.VLLM_VERSION}"
# a venv installed earlier with the other version still counts (installed() looks for any of these)
CFG.VLLM_OKS = [CFG.VENV / f".install-ok-{v}" for v in CFG.VLLM_VERSIONS.values()]
CFG.LOG_DIR = CFG.WORK / "logs"
CFG.LOG_DIR.mkdir(exist_ok=True)
# Local speech-to-text (04b_stt.py): installed only on request, into the kernel's Python like PIP_PINS.
# CTranslate2 4.8.5 wheels are built for CUDA 12 without cuDNN and open cuBLAS 12 at run time; the pip cuBLAS is
# added only on a GPU box that has no libcublas.so.12 yet.
CFG.STT_PINS = {"faster-whisper": "1.2.1", "ctranslate2": "4.8.5"}
CFG.STT_CUBLAS = {"nvidia-cublas-cu12": "12.9.1.4"}
CFG.STT_MODEL = os.environ.get("QCHAT_STT_MODEL", "small")
CFG.STT_REVISION = "536b0662742c02347bc0e980a01041f333bce120" if CFG.STT_MODEL == "small" else None

_QWEN_SAMPLING = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.0,
                  "presence_penalty": 0.0, "frequency_penalty": 0.0, "repetition_penalty": 1.0}
# Dark-Gemistry card (Nimbz): temp 0.75-1.0, top_k 0, top_p 0.95, min_p 0.05, no repetition penalty or DRY,
# because they fight the StyleTune "voice" in its lm_head.
_DG_SAMPLING = {"temperature": 1.0, "top_p": 0.95, "top_k": 0, "min_p": 0.05,
                "presence_penalty": 0.0, "frequency_penalty": 0.0, "repetition_penalty": 1.0}
# DavidAU 40B Build2 card: temp 1.0 (0.6-0.7 for tools), top_k 64, top_p 0.95, min_p 0.05, rep pen 1.0.
_B2_SAMPLING = {"temperature": 1.0, "top_p": 0.95, "top_k": 64, "min_p": 0.05,
                "presence_penalty": 0.0, "frequency_penalty": 0.0, "repetition_penalty": 1.0}

# master-is-six RP-Uncensored card (SillyTavern settings): temp 0.85, min_p 0.05, top_p 0.95, repetition penalty 1.05.
# Plus DRY (llama.cpp only; 0.8 / 1.75 / 2 are its usual RP values): it penalises repeating a sequence the story already
# has, which the plain repetition penalty (single tokens) does not catch.
_RP_SAMPLING = {"temperature": 0.85, "top_p": 0.95, "top_k": 0, "min_p": 0.05,
                "presence_penalty": 0.0, "frequency_penalty": 0.0, "repetition_penalty": 1.05,
                "dry_multiplier": 0.8, "dry_base": 1.75, "dry_allowed_length": 2}

_G4_MMPROJ = ("ggml-org/gemma-4-31B-it-GGUF", "mmproj-gemma-4-31B-it-BF16.gguf",
              "f39d380138390ea246513ff0f087352f3cfc3a1b")
_G4_DRAFT_GGUF = ("AtomicChat/gemma-4-31B-it-assistant-GGUF", "gemma-4-31B-it-assistant.Q8_0.gguf",
                  "53431ae9339f81e3aca3933ee874fcd4e625e6bb")
_G4_DRAFT_HF = ("google/gemma-4-31B-it-assistant", "627c5ec1458b9086b841a91e0512fd31fd2fbbf1")
_DG_GGUF = ("ReadyArt/Nimbz_Gemma-4-Dark-Gemistry-31B-GGUF", "c65c964373f131c2f91c424b8d321b7455ca37df")

# Qwen4 35B-A3B uncensored, FP8 safetensors (same layout as Qwen/Qwen4-35B-A3B-FP8: FP8 weights and n-gram table,
# MTP layer included). The repo also holds GGUFs (~100 GB), so only the safetensors side is downloaded.
_Q4_REPO = ("miaomiao1233/Qwen4-35B-A3B-Uncensored-Q8-GGUF", "5aa96af7ccbb3d998dd2f3efb68313c82c54dfea")
_Q4_ALLOW = ("model-*.safetensors", "*.json", "*.py", "tiktoken.model", "tokenizer-compat/*")
# vLLM from pip has no "qwen4_moe" yet (only Qwen's Docker image). Qwen4 has the layout of Qwen3.8-Flash-Next
# ("qwen4_exp", vLLM 0.30+): same config keys, other sizes. The downloaded config.json is rewritten to that name;
# the original stays next to it as config.orig.json.
_Q4_AS_EXP = {"architectures": ["Qwen4ExpForConditionalGeneration"], "model_type": "qwen4_exp",
              "text_config": {"model_type": "qwen4_exp_text"}, "vision_config": {"model_type": "qwen4_exp"}}
# Qwen4Tokenizer and Qwen4VLProcessor are Python files in the repo (same bytes as Qwen's own FP8 repo, pinned above).
_Q4_COMMON = dict(
    backend="vllm", family="qwen", repo=_Q4_REPO[0], revision=_Q4_REPO[1], allow=_Q4_ALLOW, config_patch=_Q4_AS_EXP,
    # Qwen4Tokenizer formats chats in Python (encoding_qwen4.py); vLLM needs a Jinja template, which the repo ships
    # in tokenizer-compat/ (reasoning_effort, enable_thinking, preserve_thinking, <function=...> tool calls).
    chat_template="tokenizer-compat/chat_template.jinja",
    size_gb=60, vllm_args=["--trust-remote-code"], max_ctx=1048576, yarn_max=1048576, yarn_exp=False,
    reasoning_parser="qwen3", tool_parser="qwen3_coder", sampling=_QWEN_SAMPLING,
    thinking=("off", "low", "high", "xhigh"), vision=True)

# Official Qwen4 GGUF side files: the MTP head (drafter) and the vision projector.
_Q4_GGUF = ("ggml-org/Qwen4-35B-A3B-GGUF", "d41263c4956a3c8eaec6b6f3b7139b0f82fb7f2e")
# LPFchan Multilingual-Fix v2.0: a rank-29 LoRA on output.weight only (no training, KL 0.0014). It stops Hanzi, English
# and cross-script tokens leaking into other languages, Indonesian (sea_latin) and German/Dutch (eu_latin) included.
_Q4_LPF = ("LPFchan/Qwen4-35B-A3B-Multilingual-Fix-LoRA", "qwen4-35b-a3b-multilingual-fix.gguf",
           "2e357d56a904ee2d6783a4b8cd46f570ec66b23a")

# family decides the chat template switches: "qwen" reads reasoning_effort, "gemma" reads enable_thinking.
# mtp: "heads" = MTP layers inside the GGUF/checkpoint, "draft" = separate drafter, None = off.
# allow: file patterns to download from a vLLM repo (default: the whole repo).
# config_patch: keys merged into the downloaded config.json (the original kept as config.orig.json).
# chat_template: a Jinja template file inside the vLLM repo, for --chat-template.
# llama.cpp only: lora = (repo, file, revision) of a GGUF LoRA; slots = parallel requests (default 1);
# spec_n = draft tokens per step (default 3).
# max_ctx = native context; yarn_max = limit with YaRN; yarn_exp = YaRN without an official recipe.
PRESETS = {
    "Qwen4 35B-A3B Uncensored FP8 · vLLM": dict(_Q4_COMMON, mtp="heads"),
    # master-is-six RP-Uncensored: Heretic on layers 4-39 (KL 0.0036) plus an RP / anti-slop fine-tune. Its GGUF has no
    # MTP layer (block_count 41, tensors blk.0-39 only) and no mmproj; its vision tower is the base one, untouched, so
    # the official MTP head and mmproj are loaded beside it.
    "Qwen4 35B-A3B RP-Uncensored Q8_0 + multilingual fix · llama.cpp": dict(
        backend="llama", family="qwen", repo="master-is-six/Qwen4-35B-A3B-RP-Uncensored-GGUF",
        revision="8f54e39dabdd321e01593c146213aa7499554dbf", file="Qwen4-35B-A3B-RP-Uncensored-Q8_0.gguf",
        size_gb=62, mmproj=(_Q4_GGUF[0], "mmproj-Qwen4-35B-A3B-Q8_0.gguf", _Q4_GGUF[1]), lora=_Q4_LPF,
        mtp="draft", draft_gguf=(_Q4_GGUF[0], "mtp-Qwen4-35B-A3B-Q8_0.gguf", _Q4_GGUF[1]),
        # qwen4exp MTP with 2+ draft tokens can hit a CUDA illegal memory access mid-reply (llama.cpp #33673);
        # 1 draft token ran clean there, at 87% acceptance.
        spec_n=1, slots=4,
        max_ctx=1048576, yarn_max=1048576, yarn_exp=False, sampling=_RP_SAMPLING,
        thinking=("off", "low", "high", "xhigh"), vision=True),
    "Huihui Qwen3.8 27B abliterated FP8 · vLLM": dict(
        backend="vllm", family="qwen", repo="munekazu/Huihui-Qwen3.8-27B-abliterated-FP8",
        revision="badcb1961b646b3bdf1fc9ebdd9727826a55a48f", size_gb=31, mtp="heads",
        max_ctx=262144, yarn_max=1000000, yarn_exp=False, reasoning_parser="qwen3", tool_parser="qwen3_coder",
        sampling=_QWEN_SAMPLING, thinking=("off", "low", "medium", "high", "xhigh"), vision=True),
    "Dark-Gemistry 31B FP8 (W8A16) · vLLM": dict(
        backend="vllm", family="gemma", repo="hoborific/Gemma-4-Dark-Gemistry-31B-W8A16-FP8",
        revision="6fe96dfdda65559562944624cd954ba21caaef3f", size_gb=33, mtp="draft", draft_hf=_G4_DRAFT_HF,
        # vLLM 0.32.0 picks the Humming kernel first for FP8 W8A16; its JIT compile (NVRTC, humming-kernels 0.1.17)
        # fails on molab. Marlin ships prebuilt in the vLLM wheel.
        vllm_args=["--kernel-config", json.dumps({"linear_backend_per_quant": {"w8a16_fp8": "marlin"}})],
        max_ctx=262144, yarn_max=262144, yarn_exp=False, reasoning_parser="gemma4", tool_parser="gemma4",
        sampling=_DG_SAMPLING, thinking=("off", "on"), vision=True, kv_dtype="fp8"),
    "Dark-Gemistry 31B BF16 → FP8 saat dimuat · vLLM": dict(
        backend="vllm", family="gemma", repo="Nimbz/Gemma-4-Dark-Gemistry-31B",
        revision="69b04897274140722e326f29c9f31ecbaca637ac", size_gb=65, quantization="fp8", mtp="draft",
        draft_hf=_G4_DRAFT_HF, max_ctx=262144, yarn_max=262144, yarn_exp=False, reasoning_parser="gemma4",
        tool_parser="gemma4", sampling=_DG_SAMPLING, thinking=("off", "on"), vision=True, kv_dtype="fp8"),
    "Dark-Gemistry 31B HB16-Q8_0 · llama.cpp": dict(
        backend="llama", family="gemma", repo=_DG_GGUF[0], revision=_DG_GGUF[1],
        file="Gemma-4-Dark-Gemistry-31B-HB16-Q8_0.gguf", size_gb=36.8, mmproj=_G4_MMPROJ, mtp="draft",
        draft_gguf=_G4_DRAFT_GGUF, max_ctx=262144, yarn_max=524288, yarn_exp=True,
        sampling=_DG_SAMPLING, thinking=("off", "on"), vision=True),
    "Dark-Gemistry 31B HB16-Q6_K · llama.cpp": dict(
        backend="llama", family="gemma", repo=_DG_GGUF[0], revision=_DG_GGUF[1],
        file="Gemma-4-Dark-Gemistry-31B-HB16-Q6_K.gguf", size_gb=29.7, mmproj=_G4_MMPROJ, mtp="draft",
        draft_gguf=_G4_DRAFT_GGUF, max_ctx=262144, yarn_max=524288, yarn_exp=True,
        sampling=_DG_SAMPLING, thinking=("off", "on"), vision=True),
    "Qwen3.8 27B heretic-ara Q8_0 · llama.cpp": dict(
        backend="llama", family="qwen", repo="mradermacher/Qwen3.8-27B-heretic-ara-GGUF",
        revision="f69c978f262c983cb312395d18bbce340260e89f", file="Qwen3.8-27B-heretic-ara.Q8_0.gguf",
        size_gb=29.0,
        mmproj=("mradermacher/Qwen3.8-27B-heretic-ara-GGUF", "Qwen3.8-27B-heretic-ara.mmproj-Q8_0.gguf",
                "f69c978f262c983cb312395d18bbce340260e89f"),
        mtp="heads", max_ctx=262144, yarn_max=1000000, yarn_exp=False, sampling=_QWEN_SAMPLING,
        thinking=("off", "low", "medium", "high", "xhigh"), vision=True),
    "Qwen3.8 40B Heretic Build2 i1-Q6_K · llama.cpp": dict(
        backend="llama", family="qwen", repo="mradermacher/Qwen3.8-40B-Ultimate-Heretic-Uncensored-Build2-i1-GGUF",
        revision="590ad69bc75a01d2b909f13c6454edd7d328ea57",
        file="Qwen3.8-40B-Ultimate-Heretic-Uncensored-Build2.i1-Q6_K.gguf", size_gb=32.4,
        mmproj=("mradermacher/Qwen3.8-40B-Ultimate-Heretic-Uncensored-Build2-GGUF",
                "Qwen3.8-40B-Ultimate-Heretic-Uncensored-Build2.mmproj-Q8_0.gguf",
                "98c92f851d9aef9a9516ce84d841a79c60f56db9"),
        # Build2 only works with thinking on (DavidAU card), so "off" is not offered.
        mtp="heads", max_ctx=262144, yarn_max=1000000, yarn_exp=False, sampling=_B2_SAMPLING,
        thinking=("low", "medium", "high", "xhigh"), vision=True),
}

_EMB_PREFIX = "Instruct: Given a roleplay or chat query, retrieve relevant memories, lore and facts\nQuery: "
# 0.6B: ~1 GB VRAM, default. 4B: better recall, ~4.5 GB VRAM (vLLM then leaves more room). Vectors of one model cannot
# be compared with the other's, so switching rebuilds them.
EMBEDDERS = {
    "0.6B": dict(repo="Qwen/Qwen3-Embedding-0.6B-GGUF", revision="370f27d7550e0def9b39c1f16d3fbaa13aa67728",
                 file="Qwen3-Embedding-0.6B-Q8_0.gguf", dim=1024, query_prefix=_EMB_PREFIX, vllm_util="0.92"),
    "4B": dict(repo="Qwen/Qwen3-Embedding-4B-GGUF", revision="f4602530db1d980e16da9d7d3a70294cf5c190be",
               file="Qwen3-Embedding-4B-Q8_0.gguf", dim=2560, query_prefix=_EMB_PREFIX, vllm_util="0.88"),
}
EMBEDDER = EMBEDDERS["0.6B"]

# Above a preset's max_ctx the server turns on YaRN (Qwen3.8: above 262K). Qwen4 reads 1M (1,048,576) natively.
CTX_CHOICES = {"128K": 131072, "262K": 262144, "512K": 524288, "1M": 1000000, "1M penuh (Qwen4)": 1048576}


def quant_of(preset):
    """Quantization of a preset, from its declared value, its GGUF file name, or its repo name."""
    if preset.get("quant"):
        return preset["quant"]
    text = f"{preset.get('file') or ''} {preset.get('repo') or ''}"
    m = re.search(r"(I?Q\d(?:_[A-Z0-9]+)*|BF16|F16|FP8|W8A16|W4A16|NVFP4|MXFP4|AWQ|GPTQ)", text, re.I)
    return m.group(1).upper() if m else ("BF16" if preset.get("quantization") == "fp8" else "")


def thinking_kwargs(preset, level):
    """chat_template_kwargs for a thinking level. Unknown keys are ignored by the other family's template."""
    levels = preset["thinking"]
    if level not in levels:
        # off stays off where possible; a named level becomes "on" for on/off models, "high" for Qwen levels
        if level == "off":
            level = "off" if "off" in levels else levels[0]
        elif "on" in levels:
            level = "on"
        else:
            level = "high" if "high" in levels else next((x for x in reversed(levels) if x != "off"), levels[-1])
    if preset["family"] == "gemma":
        return {"enable_thinking": level != "off", "preserve_thinking": True}
    if level == "off":
        return {"enable_thinking": False, "preserve_thinking": True}
    return {"enable_thinking": True, "reasoning_effort": level, "preserve_thinking": True}


THINKING_BUDGET = 4000  # tokens of reasoning a model that cannot turn thinking off spends before a short JSON answer


def thinking_budget(preset, level="off"):
    """Tokens to add to max_tokens of a request that asks for `level`. A preset without "off" (Build2) still thinks
    when asked for off, and its reasoning counts against max_tokens: a tight budget (500 for a few meanings) would end
    inside the reasoning and leave the answer empty."""
    if level == "off" and "off" not in preset["thinking"]:
        return THINKING_BUDGET
    return 0
