# Last used server settings are stored in the database, so a restored backup starts with them selected.
_last = STORE.meta_get("server", {}) or {}
_preset = _last.get("preset") if _last.get("preset") in PRESETS else next(iter(PRESETS))
# no saved context: 400K for a model that reads that far natively (Qwen4), else its native context
_ctx_label = next((k for k, v in CTX_CHOICES.items() if v == _last.get("ctx")),
                  "400K" if PRESETS[_preset]["max_ctx"] >= 409600 else
                  next((k for k, v in CTX_CHOICES.items() if v == PRESETS[_preset]["max_ctx"]), "262K"))
ctl_preset = mo.ui.dropdown(options=list(PRESETS), value=_preset, label="Model", full_width=True)
ctl_ctx = mo.ui.dropdown(options=CTX_CHOICES, value=_ctx_label, label="Context")
ctl_mtp = mo.ui.switch(value=_last.get("mtp", True), label="MTP (faster)")
ctl_embed = mo.ui.switch(value=_last.get("embed", True), label="Embedder (smarter memory search)")
ctl_embed_model = mo.ui.dropdown(options=list(EMBEDDERS), value=_last.get("embed_model") if _last.get("embed_model") in EMBEDDERS
                                 else EMBED_DEFAULT, label="Embedder size (+ reranker)")
ctl_hf = mo.ui.text(kind="password", full_width=True,
                     label="Hugging Face token (optional; for gated models, faster downloads, and backup)")
ctl_install = mo.ui.run_button(label="Install")
ctl_start = mo.ui.run_button(label="Start", kind="success")
ctl_stop = mo.ui.run_button(label="Stop", kind="danger")
mo.vstack([
    mo.md("### Model server"),
    ctl_preset,
    mo.hstack([ctl_ctx, ctl_mtp, ctl_embed, ctl_embed_model], justify="start", align="center", gap=2),
    ctl_hf,
    mo.md("_The token stays in kernel memory only (env `HF_TOKEN`), never in the database, on disk, or in a backup._"),
    mo.hstack([ctl_install, ctl_start, ctl_stop], justify="start"),
])
