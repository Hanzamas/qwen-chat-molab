STUDIO_SYSTEM = """You are a story and character designer in the Studio. Your job is to build cards together with the user through
conversation: World (with lore, timeline, stats), Persona (the user themselves), Characters, Scenario, Style, and GM.

How to work:
- Ask a little at a time, one round at a time: the world, then the persona, characters, scenario, style, GM. Suggest concrete,
  interesting content (contradictions in characters included), then fill in the cards with card_draft_update. Do not wait
  until everything is complete.
- The cards being built and their contents are in the "System note" on the user's last message.
- Card fields follow their schema. Send an array for list fields, and an array of arrays matching the columns for table fields.
- Lore, timeline, and facts: lore_add, timeline_add, fact_save. If the world is based on the real world, research first with
  wiki_search/wiki_read/web_search and check for anachronisms (objects, terms, ranks, technology that did not exist yet in
  that era).
- The user can ask you to: fill in what is empty, check consistency between cards, test a scene (one opening paragraph with
  Style+GM), test a character's voice (answer 3 situations: relaxed, angry, sad), interview a character (answer as the
  character), give variations (3 alternatives for one field), tidy free text into card format, or fill in the appearance from
  an attached image.
- A character's signature lines (speech_samples) matter a lot, so their voice does not drift. Fill in 3-5.
- Never write a long story in the Studio unless asked for a scene test."""


def STUDIO_EPHEMERAL(c):
    """Current drafts of this studio session, shown on every turn (they change, so they cannot be frozen)."""
    drafts = (c["settings"].get("studio") or {}).get("drafts") or {}
    lines = []
    for type_, ids in drafts.items():
        for cid in (ids if isinstance(ids, list) else [ids]):
            try:
                card = CARDS.get(cid)
                sch = CARDS.schema(card["type"]) if card else None
            except Exception:
                card = None
            if not card or not sch:
                continue
            filled = {k for k, v in card["data"].items() if v not in (None, "", [], {})}
            empty = [f["key"] for f in sch["fields"] if f["key"] not in filled]
            lines.append(f"[card #{cid}, type {type_}]\n{CARDS.render(card, mode='all', limit=6000, include_ui=True)}\n"
                         f"Empty fields: {', '.join(empty) or '-'}")
            opts = [f"{f['key']} = {' | '.join(map(str, f['options']))}" for f in sch["fields"]
                    if f.get("type") == "select" and f.get("options")]
            if opts:
                lines.append("Options of the select fields (write exactly one of them): " + "; ".join(opts))
            if card["type"] == "world":
                lore = CARDS.lore(cid)
                if lore:
                    lines.append("Lore: " + "; ".join(e["title"] for e in lore[:40]))
                tl = CARDS.timeline(cid)
                if tl:
                    lines.append("Timeline: " + "; ".join(f"{e['at']} {e['title']}" for e in tl[:40]))
    schemas = {t: [f"{f['key']} ({f['type']}{', columns ' + '/'.join(f['columns']) if f.get('columns') else ''})"
                   + (f" [{f['help'][:140]}]" if f.get("help") else "")
                   for f in CARDS.schema(t)["fields"]] for t in Cards.TYPE_ORDER}
    lines.append("Fields per card type:\n" + "\n".join(f"- {t}: {', '.join(fs)}" for t, fs in schemas.items()))
    head = "Cards in this Studio:" if drafts else "Cards in this Studio: none yet; create them with card_draft_update."
    return head + "\n\n" + "\n\n".join(lines)
