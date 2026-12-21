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
    RERANK_PORT=int(os.environ.get("QCHAT_PORT", "8000")) + 4,
    API_KEY=os.environ.get("QWEN_CHAT_API_KEY", _key_file.read_text().strip()),
    SERVED_NAME="qwen-chat",
    # QCHAT_BASE_URL points the chat at another OpenAI-compatible server (tests use a fake one).
    BASE_URL=os.environ.get("QCHAT_BASE_URL", ""),
    # Requests vLLM serves at once (the story reply, what the reader asked for, background work); it schedules them by
    # priority, so the story goes first. llama.cpp keeps one slot unless the preset sets slots (see _llama_cmd).
    PARALLEL=max(1, int(os.environ.get("QCHAT_PARALLEL", "4"))),
    VENV=Path.home() / "vllm-env",
    # vLLM per GPU driver. Native Qwen4 (qwen4 parsers, NVFP4 KV cache, MTP index sharing; vLLM PR #71659) is only in
    # nightly builds so far: driver 580+ gets the wheel of one main commit (CUDA 13.2, torch 2.14.0+cu132). Older drivers
    # keep 0.32.0, the last release with a CUDA 12.9 wheel, which cannot run Qwen4. install() picks one.
    VLLM_VERSIONS={"cu132": "0.35.0rc1.dev371+gdf69cd933", "cu129": "0.32.0"},
    VLLM_VERSION="0.35.0rc1.dev371+gdf69cd933",
    VLLM_COMMIT="df69cd9332b897b7e0f0e915cda80333cdf1a975",  # the main commit of the nightly wheel (2026-12-07)
    LLAMA_DIR=Path.home() / "llama.cpp",
    # b13042 (2026-12-07). b13024+ has the qwen4exp MTP fixes (#33702 eh_proj, #33778 hidden norm).
    LLAMA_TAG="b13042",
    LLAMA_ASSETS={
        "llama-b13042-bin-ubuntu-cuda-13.5-x64.tar.gz":
            "60969c115772da09aa88edc213ab5e9f9e5104a97499cbeb88dd5f4ed96b0b5b",
        "cudart-llama-b13042-bin-ubuntu-cuda-13.5-x64.tar.gz":
            "550606298acd06586609ff848e48da02188f02c1d581014a8acb133c8cb11ac5",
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
# uv waits 30 s per request and tries 3 times by default; torch's CUDA wheels come from pypi.nvidia.com, which timed out
# from molab ("nvidia-cuda-nvrtc ... operation timed out"). Exported before every uv install.
CFG.UV_NET = "export UV_HTTP_TIMEOUT=600 UV_HTTP_RETRIES=10; "
# vLLM builds a preset needs instead of the nightly (preset key vllm_fork), each in its own venv, installed the first
# time such a preset starts (every new molab session). mistral5: the upstream vLLM nightly at a6768a2 (Dec 19), the
# first main commit with Mistral 5 (PR 75326) and its recipe for RTX Blackwell (PR 75682: sm_120 runs the stock CUDA
# 13.2 wheel with no code changes; MXFP8 linears on FlashInfer CUTLASS, MXFP4 experts on Marlin). Nothing is patched.
# Marlin's MoE kernels come as sm_80 PTX only, which a driver older than R595 cannot load on sm_120
# ("the provided PTX was compiled with an unsupported toolchain"). With an older driver on an sm_12x GPU the server
# gets old_driver_args instead: Humming's experts, compiled here with NVRTC (faster than Marlin on sm_12x in PR 75326's
# GB10 test: same decode, +22% at 16 requests, +67% prefill at 32K).
# Optional keys: patches = (HF repo, revision, vLLM patches, FlashInfer diffs) applied after the wheel, flashinfer =
# (GitHub repo, commit) whose b12x kernels replace the installed ones, extra = more pip requirements.
CFG.VLLM_FORKS = {
    "mistral5": {
        "vllm": "0.36.0rc1.dev420+ga6768a2ac", "commit": "a6768a2ac6de2f22e2f4e48140feda967ecb6cac",
        "min_driver": 595, "old_driver_args": ["--moe-backend", "humming"],
        "venv": Path.home() / "vllm-mistral5"},
}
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

# Gryphe StyleTune card: temp 1.0, min_p 0.10, presence penalty 0.25, nothing else. No DRY or repetition penalty: the
# style lives in the retrained lm_head, and those samplers push against it.
_ST_SAMPLING = {"temperature": 1.0, "top_p": 1.0, "top_k": 0, "min_p": 0.10,
                "presence_penalty": 0.25, "frequency_penalty": 0.0, "repetition_penalty": 1.0}

# sunkencity OBLITERATED card: temp 0.7, min_p 0.08, top_k 0. Under MTP vLLM drops min_p and uses top_k 64 instead
# (LLM.spec_safe).
_OBL_SAMPLING = {"temperature": 0.7, "top_p": 0.95, "top_k": 0, "min_p": 0.08,
                 "presence_penalty": 0.0, "frequency_penalty": 0.0, "repetition_penalty": 1.0}

# nokeepai Unbound card (RP and creative writing): temp 0.6-0.8, top_p 0.95, top_k 20, repetition penalty 1.0 (never
# above 1.05: loop suppression is in the weights); its SillyTavern preset adds min_p 0.05.
_UNB_SAMPLING = {"temperature": 0.7, "top_p": 0.95, "top_k": 20, "min_p": 0.05,
                 "presence_penalty": 0.0, "frequency_penalty": 0.0, "repetition_penalty": 1.0}

# Official Qwen4 GGUF side files: the vision projector (and an MTP head sidecar, for GGUFs without their own).
# Qwen's own thinking defaults (generation_config.json), for uncensored builds whose cards give no RP sampling.
_QWEN_SAMPLING = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.0,
                  "presence_penalty": 0.0, "frequency_penalty": 0.0, "repetition_penalty": 1.0}
# master-is-six RP-Uncensored: the repo's SillyTavern preset (its DRY sampler is left out: not an OpenAI field).
_RPU_SAMPLING = {"temperature": 0.75, "top_p": 0.92, "top_k": 50, "min_p": 0.05,
                 "presence_penalty": 0.15, "frequency_penalty": 0.0, "repetition_penalty": 1.05}

# Mistral 5 Nano card: temperature 1.0, top_p 1.0, min_p 0.005, reasoning effort named in every request.
_M5_SAMPLING = {"temperature": 1.0, "top_p": 1.0, "top_k": 0, "min_p": 0.005,
                "presence_penalty": 0.0, "frequency_penalty": 0.0, "repetition_penalty": 1.0}
# vLLM's Mistral 5 Nano recipe (CFG.VLLM_FORKS["mistral5"]): Mistral's own config and tokenizer, weights from the
# consolidated files. The recipe's other flags come from _vllm_cmd: MTP with 3 drafts, the Mistral reasoning and tool
# parsers, and --max-num-seqs CFG.PARALLEL (4 unless QCHAT_PARALLEL says otherwise; the recipe caps it at 32, which a
# 1M KV cache needs on a 96 GB card).
_M5_ARGS = ["--tokenizer-mode", "mistral", "--config-format", "mistral", "--load-format", "mistral"]

_Q4_GGUF = ("ggml-org/Qwen4-35B-A3B-GGUF", "d41263c4956a3c8eaec6b6f3b7139b0f82fb7f2e")
# LPFchan Multilingual-Fix v3.1: a rank-37 LoRA on the output head only (lm_head / output.weight), no training. It stops
# Hanzi, English and cross-script tokens leaking into other languages (v3.0: English words in 18+ Latin-script languages,
# Indonesian and German included; v3.1: Cyrillic, and the U+FFFD glyph tokens blocked). llama.cpp loads the GGUF copy
# with --lora; for vLLM the PEFT copy (peft/) is merged into lm_head.weight at start (SM.merge_lm_head).
_Q4_LPF = ("LPFchan/Qwen4-35B-A3B-Multilingual-Fix-LoRA", "qwen4-35b-a3b-multilingual-fix.gguf",
           "1ae19f23ff965c646e8b751315ee23dc52221f7a")

# family decides the chat template switches: "qwen" reads reasoning_effort, "gemma" reads enable_thinking; "mistral"
# (Mistral's own tokenizer, no Jinja template) takes reasoning_effort as a request field and refuses any
# chat_template_kwargs (vLLM #75417), so LLM sends no kwargs for it.
# mtp: "heads" = MTP layers inside the GGUF/checkpoint, "draft" = separate drafter, None = off.
# allow: file patterns to download from a vLLM repo (default: the whole repo).
# config_patch: keys merged into the downloaded config.json (the original kept as config.orig.json).
# chat_template: a Jinja template file inside the vLLM repo, for --chat-template.
# vLLM only: lm_lora = (repo, revision, folder) of a PEFT LoRA on lm_head, merged into the checkpoint at start;
# spec_extra = keys added to --speculative-config.
# vLLM only: subdir = the folder of the repo that holds the checkpoint (allow then names files inside it).
# llama.cpp only: file may be a tuple of the shards of a split GGUF (all downloaded, the first one loaded);
# draft_gguf = (repo, file, revision) of a separate MTP drafter (mtp="draft");
# lora = (repo, file, revision) of a GGUF LoRA; slots = parallel requests (default 1);
# slot_ctx = KV each extra slot adds to the shared pool (default 262144);
# spec_n = draft tokens per step (default 3 with a drafter, 2 with the model's own MTP heads).
# max_ctx = native context; yarn_max = limit with YaRN; yarn_exp = YaRN without an official recipe.
PRESETS = {
    # sunkencity OBLITERATED: the refusal direction removed from Qwen's official FP8 checkpoint (same FP8 layout and
    # n-gram table), its 1565 MTP tensors and the vision tower kept. lm_head is BF16, so the LoRA merges into it as is.
    # Flags from vLLM's Qwen4 recipe for one RTX PRO 6000 (vLLM PR #72211): NVFP4 KV cache (1M context with room for
    # ~6M tokens), FP8 indexer cache, MTP with the index shared across the draft steps.
    "Qwen4 35B-A3B OBLITERATED FP8 + multilingual fix · vLLM": dict(
        backend="vllm", family="qwen", repo="sunkencity/Qwen4-35B-A3B-OBLITERATED-FP8-MTP",
        revision="df66ce3679832bb5403e40c2d0dd73029269f100",
        allow=("model-*.safetensors", "*.json", "*.py", "*.jinja", "tiktoken.model"),
        lm_lora=(_Q4_LPF[0], _Q4_LPF[2], "peft"), size_gb=60, mtp="heads",
        spec_extra={"index_share_for_mtp_iteration": True}, kv_dtype="nvfp4",
        vllm_args=["--trust-remote-code", "--disable-flashinfer-autotune", "--attention-config.indexer_kv_dtype", "fp8"],
        max_ctx=1048576, yarn_max=1048576, yarn_exp=False, reasoning_parser="qwen4", tool_parser="qwen4",
        sampling=_OBL_SAMPLING, thinking=("off", "low", "high", "xhigh"), vision=True),
    # nokeepai Unbound v1.2 (Dec 9): stock Qwen4-35B-A3B post-trained for roleplay and creative writing, uncensored
    # (card: RP-Bench R4 4.107, EQ-Bench CW v3 #1/107, MMLU-300 78.0% vs 72.7% stock, unboundBench 0.5% refused). Its
    # own multilingual cleanup cuts stray Hanzi/English from 38.2% of non-Chinese replies to 2.45% (German 0%;
    # Indonesian not in its 17-language test), so no LPF LoRA: that one was fitted to stock Qwen's lm_head. Official
    # block-128 FP8 of the BF16 weights (main = the v1.2 tag's files), 1207 MTP layer and vision tower kept. Same
    # architecture and FP8 layout as OBLITERATED, so the same vLLM flags.
    "Qwen4 35B-A3B Unbound v1.2 FP8 · vLLM": dict(
        backend="vllm", family="qwen", repo="nokeepai/Qwen4-35B-A3B-Unbound-FP8",
        revision="551aa916cc069e35eb9f5951651e29cd691dacf5",
        allow=("model-*.safetensors", "*.json", "*.py", "*.jinja", "tiktoken.model"),
        size_gb=60.2, mtp="heads",
        spec_extra={"index_share_for_mtp_iteration": True}, kv_dtype="nvfp4",
        vllm_args=["--trust-remote-code", "--disable-flashinfer-autotune", "--attention-config.indexer_kv_dtype", "fp8"],
        max_ctx=1048576, yarn_max=1048576, yarn_exp=False, reasoning_parser="qwen4", tool_parser="qwen4",
        sampling=_UNB_SAMPLING, thinking=("off", "low", "high", "xhigh"), vision=True),
    # AtomicChat Uncensored 1.8 (6M+ downloads, the most used uncensored Qwen4): the refusals edited out of the stock
    # weights (card: 0 of 20 harmful prompts refused, none of 20 safe ones), kept in the repo's fp8/ folder as block-128
    # FP8 with the same quantization config as Qwen's official FP8 (PLE converted, lm_head BF16) and the MTP layer.
    # Its card says runtime validation is still pending. The edit leaves lm_head alone, so the LPF LoRA merges as on
    # OBLITERATED. Sampling: Qwen's thinking defaults (the card's own preset, temp 0.35, is for long-context answers).
    "Qwen4 35B-A3B AtomicChat Uncensored 1.8 FP8 + multilingual fix · vLLM": dict(
        backend="vllm", family="qwen", repo="AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF",
        revision="220263cd4e7087d6f95292b1facd6445b2326a07", subdir="fp8",
        allow=("fp8/model-*.safetensors", "fp8/*.json", "fp8/*.py", "fp8/*.jinja", "fp8/tiktoken.model"),
        lm_lora=(_Q4_LPF[0], _Q4_LPF[2], "peft"), size_gb=60.2, mtp="heads",
        spec_extra={"index_share_for_mtp_iteration": True}, kv_dtype="nvfp4",
        vllm_args=["--trust-remote-code", "--disable-flashinfer-autotune", "--attention-config.indexer_kv_dtype", "fp8"],
        max_ctx=1048576, yarn_max=1048576, yarn_exp=False, reasoning_parser="qwen4", tool_parser="qwen4",
        sampling=_QWEN_SAMPLING, thinking=("off", "low", "high", "xhigh"), vision=True),
    # Gryphe StyleTune: OpenUncensored's abliteration (2/100 refusals, MMLU 71.3%) with only lm_head retrained on
    # narrative data: 35% fewer cliches with thinking on, 58% with thinking off (card, 200 RP prompts). Everything else
    # is OpenUncensored's. mradermacher's static Q8_0 keeps the MTP layer (blk.40 nextn), which llama.cpp's qwen4exp
    # reads from the model itself; drafts then go through this lm_head too. The vision tower is the base one, so the
    # official mmproj fits. The LPF LoRA was made against Qwen's lm_head; on this one it should still mostly hold back
    # leaked tokens, but nobody has measured that yet.
    "Qwen4 35B-A3B StyleTune Q8_0 + multilingual fix · llama.cpp": dict(
        backend="llama", family="qwen", repo="mradermacher/Qwen4-35B-A3B-StyleTune-GGUF",
        revision="a89643225e47a77d13295aa3eb3ef0e1728c0cc3", file="Qwen4-35B-A3B-StyleTune.Q8_0.gguf",
        size_gb=60.3, mmproj=(_Q4_GGUF[0], "mmproj-Qwen4-35B-A3B-Q8_0.gguf", _Q4_GGUF[1]), lora=_Q4_LPF,
        mtp="heads",
        # qwen4exp MTP with 2+ draft tokens can hit a CUDA illegal memory access mid-reply (llama.cpp #33673);
        # 1 draft token ran clean there, at 87% acceptance.
        spec_n=1, slots=4,
        max_ctx=1048576, yarn_max=1048576, yarn_exp=False, sampling=_ST_SAMPLING,
        thinking=("off", "low", "high", "xhigh"), vision=True),
    # dealignai UNCENSORED: abliterated stock Qwen4 with imatrix GGUFs made after the edit; #1 of 10 uncensored Q4 builds
    # in one community test (@Yamada_Ryoooo, Dec 5: 73.6 vs 70.7 for the next). Q8_0 has the n-gram (engram) table
    # inside, KL 0.0117 vs BF16; the MTP head is a separate drafter (mtp-Q8_0, 51.6% accepted on the card). 1 draft
    # token for the same llama.cpp qwen4exp MTP crash as StyleTune. lm_head is the stock one, so the LPF LoRA fits.
    "Qwen4 35B-A3B dealignai UNCENSORED Q8_0 + multilingual fix · llama.cpp": dict(
        backend="llama", family="qwen", repo="dealignai/Qwen4-35B-A3B-UNCENSORED-GGUF",
        revision="0f8c3565aecedec3d233f20a5bd5ffb1f7b4fa1a", file="Qwen4-35B-A3B-Q8_0.gguf", size_gb=61.4,
        mmproj=("dealignai/Qwen4-35B-A3B-UNCENSORED-GGUF", "mmproj-Qwen4-35B-A3B-BF16.gguf",
                "0f8c3565aecedec3d233f20a5bd5ffb1f7b4fa1a"), lora=_Q4_LPF,
        mtp="draft", draft_gguf=("dealignai/Qwen4-35B-A3B-UNCENSORED-GGUF", "mtp-Qwen4-35B-A3B-Q8_0.gguf",
                                 "0f8c3565aecedec3d233f20a5bd5ffb1f7b4fa1a"),
        spec_n=1, slots=4,
        max_ctx=1048576, yarn_max=1048576, yarn_exp=False, sampling=_QWEN_SAMPLING,
        thinking=("off", "low", "high", "xhigh"), vision=True),
    # master-is-six RP-Uncensored v4: an uncensored roleplay build. Its card claims EQ-Bench 82.86 and no slop, all
    # measured by its maker; nobody else has checked. Q8_0 in 3 shards, a 4-bit MTP drafter, its own mmproj. A tuned
    # model, so no LPF LoRA (made against stock lm_head). Sampling from the repo's SillyTavern preset.
    "Qwen4 35B-A3B RP-Uncensored v4 Q8_0 · llama.cpp": dict(
        backend="llama", family="qwen", repo="master-is-six/Qwen4-35B-A3B-RP-Uncensored-GGUF",
        revision="c52a36304bc50b0012c9fd5b6bd028d21478e852",
        file=("Qwen4-35B-A3B-RP-Uncensored-Q8_0-00001-of-00003.gguf", "Qwen4-35B-A3B-RP-Uncensored-Q8_0-00002-of-00003.gguf",
              "Qwen4-35B-A3B-RP-Uncensored-Q8_0-00003-of-00003.gguf"), size_gb=61.2,
        mmproj=("master-is-six/Qwen4-35B-A3B-RP-Uncensored-GGUF", "Qwen4-35B-A3B-RP-Uncensored-mmproj-F16.gguf",
                "c52a36304bc50b0012c9fd5b6bd028d21478e852"),
        mtp="draft", draft_gguf=("master-is-six/Qwen4-35B-A3B-RP-Uncensored-GGUF",
                                 "mtp/draft-Qwen4-35B-A3B-RP-Uncensored-4bit.gguf",
                                 "c52a36304bc50b0012c9fd5b6bd028d21478e852"),
        spec_n=1, slots=4,
        max_ctx=1048576, yarn_max=1048576, yarn_exp=False, sampling=_RPU_SAMPLING,
        thinking=("off", "low", "high", "xhigh"), vision=True),
    # HauhauCS Balanced (Dec 15): uncensored stock Qwen4, 0 refusals in 465 prompts by its maker's tests, no change to
    # the training data; the maker picks this variant for long roleplay. Q8_K_P is its own Q8 mix (a quant level better
    # for 5-15% more size), with the n-gram (engram) table at Q8_0 and Qwen's December MTP head inside. The card
    # suggests 2 drafts for RP; 1 here for the llama.cpp qwen4exp MTP crash (StyleTune). Its maker does not say whether
    # lm_head is the stock one, so no LPF LoRA. Sampling: Qwen's thinking defaults, as its card says.
    "Qwen4 35B-A3B HauhauCS Uncensored Balanced Q8_K_P · llama.cpp": dict(
        backend="llama", family="qwen", repo="HauhauCS/Qwen4-35B-A3B-Uncensored-HauhauCS-Balanced",
        revision="0750406588815b19857082c9c05c7ba4ba05ce21",
        file="Qwen4-35B-A3B-Uncensored-HauhauCS-Balanced-Q8_K_P.gguf", size_gb=61.4,
        mmproj=("HauhauCS/Qwen4-35B-A3B-Uncensored-HauhauCS-Balanced",
                "mmproj-Qwen4-35B-A3B-Uncensored-HauhauCS-Balanced-f16.gguf", "0750406588815b19857082c9c05c7ba4ba05ce21"),
        mtp="heads", spec_n=1, slots=4,
        max_ctx=1048576, yarn_max=1048576, yarn_exp=False, sampling=_QWEN_SAMPLING,
        thinking=("off", "low", "high", "xhigh"), vision=True),
    # Mistral 5 Nano Preview (NemoChonk-Nano-95B-A7B, Dec 16): 95.2B MoE, 6.7B active, 1M context, image input, MXFP4
    # experts and an MTP drafter in the checkpoint (63 GB, one GPU). Indonesian is among its languages. Artificial
    # Analysis Intelligence Index 35.7 vs 24.7 for Qwen4 35B-A3B (Mistral's card). Reasoning effort low, high or max;
    # it cannot be turned off. Served by the upstream vLLM nightly the way its recipe does on one RTX PRO 6000
    # (vllm_fork mistral5): MXFP4 experts, MXFP8 linears, 3 MTP drafts.
    # synthetic0x Heretic: refusals removed (0/24 held-out prompts in 8 languages, 0 script leaks in multilingual
    # prose), MMLU-Pro unchanged (78.0% vs 76.8% low, 79.8% vs 80.4% high). Same files and precision as Mistral's.
    "Mistral 5 Nano 95B-A7B Heretic MXFP4 · vLLM": dict(
        backend="vllm", family="mistral", repo="synthetic0x/NemoChonk-Nano-95B-A7B-Heretic",
        revision="10de1c683c072e9aa50965cd629faad8e1e76a1c", vllm_fork="mistral5",
        allow=("consolidated*", "params.json", "tekken.json"), size_gb=63.3, mtp="heads",
        vllm_args=_M5_ARGS,
        max_ctx=1048576, yarn_max=1048576, yarn_exp=False, reasoning_parser="mistral", tool_parser="mistral",
        sampling=_M5_SAMPLING, thinking=("low", "high", "max"), vision=True),
    # OpenUncensored: refusals 98 -> 3 of 100 (effort low) and 99 -> 2 (high), graded by two judges of different
    # families; MMLU 88.3% -> 86.7% (not significant, p = 0.36), KL 0.031 on harmless prompts. 72 dense tensors edited,
    # every expert, the vision encoder and the MTP drafter byte-identical to Mistral's.
    "Mistral 5 Nano 95B-A7B Uncensored (OpenUncensored) MXFP4 · vLLM": dict(
        backend="vllm", family="mistral", repo="OpenUncensored/NemoChonk-Nano-95B-A7B-Uncensored",
        revision="ebe02149e9b716be26b00563031bbeed35c69ba2", vllm_fork="mistral5",
        allow=("consolidated*", "params.json", "tekken.json"), size_gb=63.3, mtp="heads",
        vllm_args=_M5_ARGS,
        max_ctx=1048576, yarn_max=1048576, yarn_exp=False, reasoning_parser="mistral", tool_parser="mistral",
        sampling=_M5_SAMPLING, thinking=("low", "high", "max"), vision=True),
    # kitaniai Abliterated (Dec 17): a rank-6 refusal subspace projected out of every matrix that writes to the residual
    # streams, FP8 scales recomputed; no fine-tuning. Refused 1 of 64 held-out harmful prompts (base: 64), GSM8K 98.7%
    # vs 97.3% for the base. Its card serves it with the same vLLM flags as here.
    "Mistral 5 Nano 95B-A7B Abliterated (kitaniai) MXFP4 · vLLM": dict(
        backend="vllm", family="mistral", repo="kitaniai/NemoChonk-Nano-95B-A7B-Abliterated",
        revision="c6818247c249fa6ac49845d044aada502ef6416f", vllm_fork="mistral5",
        allow=("consolidated*", "params.json", "tekken.json"), size_gb=63.3, mtp="heads",
        vllm_args=_M5_ARGS,
        max_ctx=1048576, yarn_max=1048576, yarn_exp=False, reasoning_parser="mistral", tool_parser="mistral",
        sampling=_M5_SAMPLING, thinking=("low", "high", "max"), vision=True),
}

_EMB_PREFIX = "Instruct: Given a roleplay or chat query, retrieve relevant memories, lore and facts\nQuery: "
# 4B: default, better recall, ~4.5 GB VRAM (vLLM then leaves more room). 0.6B: ~1 GB VRAM. Vectors of one model cannot
# be compared with the other's, so switching rebuilds them.
EMBEDDERS = {
    "0.6B": dict(repo="Qwen/Qwen3-Embedding-0.6B-GGUF", revision="370f27d7550e0def9b39c1f16d3fbaa13aa67728",
                 file="Qwen3-Embedding-0.6B-Q8_0.gguf", dim=1024, query_prefix=_EMB_PREFIX, vllm_util="0.92"),
    "4B": dict(repo="Qwen/Qwen3-Embedding-4B-GGUF", revision="f4602530db1d980e16da9d7d3a70294cf5c190be",
               file="Qwen3-Embedding-4B-Q8_0.gguf", dim=2560, query_prefix=_EMB_PREFIX, vllm_util="0.88"),
}
EMBED_DEFAULT = "4B"
EMBEDDER = EMBEDDERS[EMBED_DEFAULT]

# Reranker: runs beside the embedder (same switch). After the hybrid search (BM25 + vectors, RRF) it reads each
# (query, text) pair and keeps the best (memories, fact book, lore, what characters know, the auditors' small context).
# Official Qwen3-Reranker weights: 0.6B as converted by ggml-org (default, ~0.7 GB); 4B Q8_0 converted with the official
# convert_hf_to_gguf.py and benchmarked through llama-server /v1/rerank (~4.3 GB). vram: share of the GPU vLLM leaves it.
RERANKERS = {
    "0.6B": dict(repo="ggml-org/Qwen3-Reranker-0.6B-Q8_0-GGUF", revision="a02f48bb4f057028298c21fa033da2b30d7742d5",
                 file="qwen3-reranker-0.6b-q8_0.gguf", vram=0.01),
    "4B": dict(repo="Voodisss/Qwen3-Reranker-4B-GGUF-llama_cpp", revision="1b452c803342e73ac3644551b727dfd51a09fd5b",
               file="Qwen3-Reranker-4B.Q8_0.gguf", vram=0.05),
}
RERANK_DEFAULT = os.environ.get("QCHAT_RERANK_MODEL") if os.environ.get("QCHAT_RERANK_MODEL") in RERANKERS else "0.6B"

# Above a preset's max_ctx the server turns on YaRN (Qwen3.8: above 262K). Qwen4 reads 1M (1,048,576) natively.
# The choice is the story's window (compaction at 80% of it); a llama.cpp preset with several slots gets a larger KV
# pool on top (see _llama_cmd). 400K is the default: past ~256K a 3B-active model starts to drift, and compaction
# starts at ~320K.
CTX_CHOICES = {"128K": 131072, "262K": 262144, "400K": 409600, "512K": 524288, "1M": 1000000,
               "1M penuh (Qwen4)": 1048576}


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
    # the top level has two names: Qwen4's xhigh, Mistral 5's max
    if level in ("xhigh", "max") and level not in levels:
        level = next((x for x in ("xhigh", "max") if x in levels), level)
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
    if preset["family"] == "mistral":
        return {"reasoning_effort": level}  # a request field for Mistral's tokenizer (LLM.think_fields)
    if level == "off":
        # reasoning_effort named too: vLLM merges the server's default kwargs under the request's, and Qwen4's
        # encoder refuses enable_thinking=False next to a default effort ("conflict thinking settings").
        return {"enable_thinking": False, "reasoning_effort": "off", "preserve_thinking": True}
    return {"enable_thinking": True, "reasoning_effort": level, "preserve_thinking": True}


THINKING_BUDGET = 4000  # tokens of reasoning a model that cannot turn thinking off spends before a short JSON answer


def thinking_budget(preset, level="off"):
    """Tokens to add to max_tokens of a request that asks for `level`. A preset without "off" (Build2) still thinks
    when asked for off, and its reasoning counts against max_tokens: a tight budget (500 for a few meanings) would end
    inside the reasoning and leave the answer empty."""
    if level == "off" and "off" not in preset["thinking"]:
        return THINKING_BUDGET
    return 0
