"""Transcript sources: OpenCode SQLite export, Antigravity JSON export, and CLI-adjacent helpers."""
import datetime
import glob
import json
import os
import sqlite3

from .markdown import markdown_to_html
from .media_paths import (
    InlineImageEmbedder,
    _format_size_stats,
    _format_switch_val,
    _parse_iso_epoch,
    _short_model_name,
    format_iso_local,
    resolve_out_path,
    ts,
)
from .security import (
    _format_redact_stats,
    _print_redact_summary,
    esc,
    highlight_code_html,
)
from .template import wrap_html_document
from .turn_renderer import (
    _flush_turn,
    _new_turn_state,
    render_sys_row,
    render_thought_row,
    render_tool_row,
    render_user_turn_html,
)


def export_opencode(sid, out_path=None):
    db_path = os.path.expanduser("~/.local/share/opencode/opencode.db")
    db = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    try:
        session = db.execute("SELECT title, directory FROM session_v2 WHERE id=?", (sid,)).fetchone()
        title = session["title"] if session and session["title"] else sid
        out_path = resolve_out_path(out_path, title)
        embedder = InlineImageEmbedder()

        msgs = db.execute(
            "SELECT id, type, seq, time_created, data FROM session_message WHERE session_id=? ORDER BY seq",
            (sid,),
        ).fetchall()

        parts_by_msg = {}
        for p in db.execute(
            "SELECT message_id, ordinal, type, data FROM session_part WHERE session_id=? ORDER BY message_id, ordinal",
            (sid,),
        ):
            parts_by_msg.setdefault(p["message_id"], []).append({"type": p["type"], "data": json.loads(p["data"])})
    finally:
        db.close()

    for m in msgs:
        if m["type"] != "assistant" or m["id"] in parts_by_msg:
            continue
        try:
            inline = json.loads(m["data"]).get("content") or []
        except Exception:
            inline = []
        if inline:
            parts_by_msg[m["id"]] = [
                {"type": i.get("type", "?"), "data": i} for i in inline if isinstance(i, dict)
            ]

    user_turn = 0
    blocks = []
    cur_turn = None
    last_user_ts = None

    for m in msgs:
        mtype, t = m["type"], m["time_created"]
        data = json.loads(m["data"])
        when = ts(t)

        if mtype == "user":
            _flush_turn(cur_turn, blocks)
            cur_turn = None
            user_turn += 1
            last_user_ts = t / 1000.0 if t else None
            user_attachments = []
            for p in parts_by_msg.get(m["id"], []):
                if p["type"] == "file":
                    pd = p["data"]
                    url = pd.get("url", "")
                    fname = pd.get("filename") or os.path.basename(url) or "attachment"
                    mime = pd.get("mime") or pd.get("mimeType") or ""
                    user_attachments.append({"uri": url, "name": fname, "meta": mime})
            blocks.append(render_user_turn_html(user_turn, when, data.get("text", ""), embedder, extra_attachments=user_attachments))

        elif mtype == "synthetic":
            txt = data.get("text", "").strip()
            if cur_turn is not None:
                if t:
                    t_s = t / 1000.0
                    if cur_turn["end_ts"] is None or t_s > cur_turn["end_ts"]:
                        cur_turn["end_ts"] = t_s
                s_html, s_prev = render_sys_row("System context", txt, lang="xml")
                cur_turn["traces"].append(("sys", s_html, s_prev, False))
            else:
                blocks.append(
                    f'<details class="meta-details"><summary>System context injected at {esc(when)}</summary>'
                    f'<pre><code>{highlight_code_html(txt, lang="xml")}</code></pre></details>'
                )

        elif mtype == "system":
            notice = data.get("metadata", {}).get("notice", "system")
            txt = data.get("text", "").strip()
            if cur_turn is not None:
                s_html, s_prev = render_sys_row(f"System notice ({notice})", txt, lang=None, allow_cli=True)
                cur_turn["traces"].append(("sys", s_html, s_prev, False))
            else:
                blocks.append(
                    f'<details class="meta-details"><summary>System notice at {esc(when)} ({esc(notice)})</summary>'
                    f'<pre><code>{highlight_code_html(txt, allow_cli=True)}</code></pre></details>'
                )

        elif mtype in ("agent-switched", "model-switched"):
            _flush_turn(cur_turn, blocks)
            cur_turn = None
            raw_detail = data.get("agent") or data.get("model") or {k: v for k, v in data.items() if k != "time"}
            detail = _format_switch_val(raw_detail)
            short_d = _short_model_name(detail)
            div_html = f'<div class="switch-divider" title="{esc(detail)} · {esc(when)}"><span>Switched to {esc(short_d)}</span></div>'
            if not (blocks and blocks[-1].startswith('<div class="switch-divider"') and f"<span>Switched to {esc(short_d)}</span>" in blocks[-1]):
                blocks.append(div_html)

        elif mtype == "idle":
            continue

        elif mtype == "assistant":
            if cur_turn is None:
                cur_turn = _new_turn_state()
                if last_user_ts is not None:
                    cur_turn["start_ts"] = last_user_ts

            t_info = data.get("time") or {}
            c_ms = t_info.get("created") or t
            e_ms = t_info.get("completed") or t
            if c_ms:
                c_s = c_ms / 1000.0
                if cur_turn["start_ts"] is None or c_s < cur_turn["start_ts"]:
                    cur_turn["start_ts"] = c_s
            if e_ms:
                e_s = e_ms / 1000.0
                if cur_turn["end_ts"] is None or e_s > cur_turn["end_ts"]:
                    cur_turn["end_ts"] = e_s

            model = data.get("model", {}).get("id", "")
            tok = data.get("tokens") or {}
            if tok or model:
                cache = tok.get("cache") or {}
                prev_out = cur_turn["stats"]["output"] if cur_turn["stats"] else 0
                step_out = (tok.get("output") or 0) + (tok.get("reasoning") or 0)
                cur_turn["stats"] = {
                    "input": tok.get("input") or 0,
                    "output": prev_out + step_out,
                    "cache_read": cache.get("read") or 0,
                    "model": model,
                    "when": ts(e_ms) if e_ms else when,
                }

            for p in parts_by_msg.get(m["id"], []):
                pd = p["data"]
                ptype = p["type"]
                if ptype == "reasoning":
                    think_txt = (pd.get("text") or "").strip()
                    if think_txt:
                        t_html, t_prev = render_thought_row(think_txt, embedder)
                        cur_turn["traces"].append(("thought", t_html, t_prev, False))
                elif ptype == "tool":
                    state = pd.get("state", {})
                    name = pd.get("name", "?")
                    inp = state.get("input", {})
                    texts = [c.get("text", "") for c in state.get("content", []) if c.get("type") == "text"]
                    body = "\n".join(texts).strip()
                    meta = state.get("metadata", {})
                    exit_code = meta.get("exit", "")
                    status = state.get("status", "?")
                    status_label = f"{status}" + (f", exit {exit_code}" if exit_code != "" else "")
                    skip_imgs = any(s in json.dumps(inp, ensure_ascii=False) for s in ("export-transcript.py", "export-html.py"))
                    row_html, figs, is_err, prev_s = render_tool_row(name, inp, body, status_label, embedder, skip_imgs)
                    cur_turn["traces"].append(("tool", row_html, prev_s, is_err))
                    cur_turn["media_cards"].extend(figs)
                elif ptype == "text":
                    txt = (pd.get("text") or "").strip()
                    if txt:
                        cur_turn["chats"].append(markdown_to_html(txt, embedder))
                elif ptype == "step-start":
                    continue
                else:
                    cur_turn["unknown_parts"].append(
                        f'<details class="meta-details"><summary>Part: {esc(ptype)}</summary>'
                        f'<pre><code>{highlight_code_html(json.dumps(pd, indent=2, ensure_ascii=False), lang="json")}</code></pre></details>'
                    )

    _flush_turn(cur_turn, blocks)

    exported_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    meta_items = [
        ("Host", "OpenCode"),
        ("Session ID", f"<code>{esc(sid)}</code>"),
        ("Directory", f"<code>{esc(session['directory'] if session else 'n/a')}</code>"),
        ("Exported", esc(exported_str)),
        ("Embedded Images", _format_size_stats(embedder)),
        ("Secret Redaction", _format_redact_stats()),
    ]
    full_html = wrap_html_document(title, meta_items, "\n".join(blocks))

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(full_html)

    print("wrote", out_path, os.path.getsize(out_path), "bytes")
    if embedder.embedded_names:
        print(
            f"embedded {embedder.embedded_count} image(s) "
            f"({embedder.raw_bytes_total / 1024:.0f} KB -> {embedder.embedded_bytes_total / 1024:.0f} KB): "
            f"{', '.join(embedder.embedded_names)}"
        )
    _print_redact_summary()


def get_antigravity_title(cid):
    db_path = os.path.expanduser("~/.gemini/antigravity-cli/conversation_summaries.db")
    if not os.path.exists(db_path):
        return None
    try:
        db = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            row = db.execute(
                "SELECT title FROM conversation_summaries WHERE conversation_id=?",
                (cid,),
            ).fetchone()
            return row[0] if row and row[0] else None
        finally:
            db.close()
    except Exception:
        return None


def find_antigravity_transcript(cid=None):
    base = os.path.expanduser("~/.gemini/antigravity-cli/brain")
    if cid:
        p = os.path.join(base, cid, ".system_generated", "logs", "transcript_full.jsonl")
        if os.path.exists(p):
            return cid, p
        raise FileNotFoundError(f"Transcript not found for conversation {cid}: {p}")

    candidates = glob.glob(os.path.join(base, "*", ".system_generated", "logs", "transcript_full.jsonl"))
    if not candidates:
        raise FileNotFoundError(f"No transcript_full.jsonl files found under {base}")
    latest = max(candidates, key=os.path.getmtime)
    detected_cid = os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(latest))))
    return detected_cid, latest


def export_antigravity(cid, out_path=None):
    cid, src = find_antigravity_transcript(cid)
    title = get_antigravity_title(cid) or cid
    out_path = resolve_out_path(out_path, title)
    embedder = InlineImageEmbedder()

    steps = []
    with open(src, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                steps.append(json.loads(line))

    user_turns = 0
    assistant_steps = 0
    blocks = []
    cur_turn = None
    last_user_ts = None

    i = 0
    while i < len(steps):
        s = steps[i]
        idx = s.get("step_index")
        stype = s.get("type")
        iso_raw = s.get("created_at", "")
        created_at = format_iso_local(iso_raw)
        step_epoch = _parse_iso_epoch(iso_raw)
        model = s.get("model", "")

        if stype == "USER_INPUT":
            _flush_turn(cur_turn, blocks)
            cur_turn = None
            user_turns += 1
            last_user_ts = step_epoch
            user_attachments = []
            for key in ("media", "images", "attachments", "files"):
                for item in s.get(key) or []:
                    if isinstance(item, str):
                        val = item
                        fname = os.path.basename(val) or "attachment"
                        meta = ""
                    elif isinstance(item, dict):
                        val = item.get("uri") or item.get("url") or item.get("path") or item.get("data") or ""
                        fname = item.get("filename") or item.get("name") or os.path.basename(val) or "attachment"
                        mime = item.get("mime_type") or item.get("mimeType") or item.get("mime") or ""
                        sz = item.get("size") or item.get("bytes")
                        meta_parts = [p for p in (mime, f"{sz} bytes" if sz else "") if p]
                        meta = ", ".join(meta_parts)
                    else:
                        continue
                    if val:
                        user_attachments.append({"uri": val, "name": fname, "meta": meta})
            blocks.append(render_user_turn_html(user_turns, created_at, s.get("content", ""), embedder, extra_attachments=user_attachments))
            i += 1

        elif stype == "SYSTEM_MESSAGE":
            txt = s.get("content", "")
            if cur_turn is not None:
                if step_epoch is not None and (cur_turn["end_ts"] is None or step_epoch > cur_turn["end_ts"]):
                    cur_turn["end_ts"] = step_epoch
                s_html, s_prev = render_sys_row(f"System notice (step {idx})", txt, lang="xml")
                cur_turn["traces"].append(("sys", s_html, s_prev, False))
            else:
                blocks.append(
                    f'<details class="meta-details"><summary>System Notice (step {esc(idx)}, {esc(created_at)})</summary>'
                    f'<pre><code>{highlight_code_html(txt, lang="xml", allow_cli=True)}</code></pre></details>'
                )
            i += 1

        elif stype == "PLANNER_RESPONSE":
            assistant_steps += 1
            if cur_turn is None:
                cur_turn = _new_turn_state()
                if last_user_ts is not None:
                    cur_turn["start_ts"] = last_user_ts

            if step_epoch is not None:
                if cur_turn["start_ts"] is None or step_epoch < cur_turn["start_ts"]:
                    cur_turn["start_ts"] = step_epoch
                if cur_turn["end_ts"] is None or step_epoch > cur_turn["end_ts"]:
                    cur_turn["end_ts"] = step_epoch

            think_txt = (s.get("thinking") or "").strip()
            if think_txt:
                t_html, t_prev = render_thought_row(think_txt, embedder)
                cur_turn["traces"].append(("thought", t_html, t_prev, False))

            tcs = s.get("tool_calls") or []
            paired_outputs = []
            j = 1
            while len(paired_outputs) < len(tcs) and i + j < len(steps) and steps[i + j].get("type") == "GENERIC":
                paired_outputs.append(steps[i + j])
                j += 1

            for po in paired_outputs:
                po_epoch = _parse_iso_epoch(po.get("created_at", ""))
                if po_epoch is not None and (cur_turn["end_ts"] is None or po_epoch > cur_turn["end_ts"]):
                    cur_turn["end_ts"] = po_epoch

            for tc_idx, tc in enumerate(tcs):
                name = tc.get("name", "unknown")
                args = tc.get("arguments", tc.get("args", tc))
                args_str = json.dumps(args, indent=2, ensure_ascii=False) if not isinstance(args, str) else args
                body = paired_outputs[tc_idx].get("content", "").strip() if tc_idx < len(paired_outputs) else ""
                status_label = "completed" if tc_idx < len(paired_outputs) else "dispatched"
                skip_imgs = any(tok in args_str for tok in ("export-transcript.py", "export-html.py"))
                row_html, figs, is_err, prev_s = render_tool_row(name, args, body, status_label, embedder, skip_imgs)
                cur_turn["traces"].append(("tool", row_html, prev_s, is_err))
                cur_turn["media_cards"].extend(figs)

            in_tok = s.get("input_tokens") or 0
            ca_tok = s.get("cache_read_tokens") or 0
            out_tok = s.get("output_tokens") or 0
            if in_tok or out_tok or ca_tok or model:
                prev_out = cur_turn["stats"]["output"] if cur_turn["stats"] else 0
                cur_turn["stats"] = {
                    "input": in_tok,
                    "output": prev_out + out_tok,
                    "cache_read": ca_tok,
                    "model": model,
                    "when": created_at,
                }

            chat_text = (s.get("content") or "").rstrip()
            if chat_text:
                cur_turn["chats"].append(markdown_to_html(chat_text, embedder))

            i += 1 + len(paired_outputs)

        elif stype == "GENERIC":
            _flush_turn(cur_turn, blocks)
            cur_turn = None
            blocks.append(
                f'<details class="meta-details"><summary>Output ({esc(created_at)})</summary>'
                f'<div class="code-wrap"><button class="copy-btn" type="button" onclick="copyCode(this)">Copy</button>'
                f'<pre><code>{highlight_code_html(s.get("content", ""), allow_cli=True)}</code></pre></div></details>'
            )
            i += 1

        else:
            _flush_turn(cur_turn, blocks)
            cur_turn = None
            blocks.append(
                f'<details class="meta-details"><summary>Unknown Step ({esc(stype)}, step {esc(idx)}) · {esc(created_at)}</summary>'
                f'<pre><code>{highlight_code_html(json.dumps(s, indent=2, ensure_ascii=False), lang="json")}</code></pre></details>'
            )
            i += 1

    _flush_turn(cur_turn, blocks)

    exported_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    meta_items = [
        ("Host", "Antigravity"),
        ("Conversation ID", f"<code>{esc(cid)}</code>"),
        ("Source", f"<code>{esc(src)}</code>"),
        ("Summary", f"{user_turns} user turn(s) · {assistant_steps} assistant step(s)"),
        ("Embedded Images", _format_size_stats(embedder)),
        ("Secret Redaction", _format_redact_stats()),
    ]
    full_html = wrap_html_document(title, meta_items, "\n".join(blocks))

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(full_html)

    print(f"wrote {out_path} {os.path.getsize(out_path)} bytes")
    if embedder.embedded_names:
        print(
            f"embedded {embedder.embedded_count} image(s) "
            f"({embedder.raw_bytes_total / 1024:.0f} KB -> {embedder.embedded_bytes_total / 1024:.0f} KB): "
            f"{', '.join(embedder.embedded_names)}"
        )
    _print_redact_summary()
