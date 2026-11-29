"""Conversation turn renderers: user bubbles, traces, tool rows, assistant turns."""
import json
import os
import re

from .markdown import markdown_to_html
from .media_paths import (
    IMAGE_GEN_TOOLS,
    _fmt_duration,
    _fmt_k,
    _short_model_name,
    _short_path,
    render_tool_images_html,
)
from .security import _detect_lang, esc, highlight_code_html, maybe_redact


def parse_user_input(raw):
    req_m = re.search(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", raw, re.DOTALL)
    user_body = req_m.group(1) if req_m else raw

    expansions = re.findall(r"<antigem-expansion[^>]*>.*?</antigem-expansion>", user_body, re.DOTALL)
    cmds = [
        c.strip()
        for c in re.findall(r'<antigem-expansion\b[^>]*\bcommand="([^"]*)"', user_body)
        if c.strip()
    ]
    clean_prompt = re.sub(r"<antigem-expansion[^>]*>.*?</antigem-expansion>", "", user_body, flags=re.DOTALL).strip()

    meta = re.findall(r"<ADDITIONAL_METADATA>.*?</ADDITIONAL_METADATA>", raw, re.DOTALL)
    context_parts = expansions + meta
    return clean_prompt, "\n\n".join(context_parts).strip(), cmds


def _format_attach_meta(meta_str):
    if not meta_str:
        return ""
    parts = []
    for tok in str(meta_str).split(","):
        t = tok.strip()
        if not t:
            continue
        m_b = re.fullmatch(r"(\d+)\s*bytes?", t, re.IGNORECASE)
        if m_b:
            n = int(m_b.group(1))
            if n < 1024:
                t = f"{n} B"
            elif n < 1024 * 1024:
                t = f"{n / 1024:.0f} KB"
            else:
                t = f"{n / (1024 * 1024):.1f} MB"
        parts.append(t)
    return " · ".join(parts)


def parse_attached_files(raw):
    """Extracts structured file/image attachments from <attached-files> blocks."""
    out = []
    for block in re.findall(r"<attached-files>(.*?)</attached-files>", raw or "", re.DOTALL):
        for line in block.splitlines():
            m = re.match(r"^\s*-\s+`([^`]+)`(?:\s*\(([^)]+)\))?\s*$", line.strip())
            if m:
                path = m.group(1).strip()
                meta = (m.group(2) or "").strip()
                out.append({"uri": path, "name": os.path.basename(path) or "attachment", "meta": meta})
    return out


def render_user_attachments_html(attachments, embedder):
    """Renders user-uploaded images as a compact gallery pill and files as chips."""
    if not attachments:
        return ""
    imgs = []
    chips = []
    seen = set()

    for att in attachments:
        if isinstance(att, str):
            raw_val, fname, meta = att, os.path.basename(att) or "attachment", ""
        elif isinstance(att, dict):
            raw_val = att.get("uri") or att.get("url") or att.get("path") or att.get("data") or ""
            fname = att.get("name") or att.get("filename") or os.path.basename(raw_val) or "attachment"
            meta = att.get("meta") or ""
        else:
            continue
        if not raw_val:
            continue

        clean_val = raw_val[7:] if raw_val.startswith("file://") else raw_val
        dedupe_key = clean_val if clean_val.startswith(("data:", "http://", "https://")) else os.path.abspath(os.path.expanduser(clean_val))
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)

        uri = embedder.to_data_uri(clean_val) if embedder else None
        if uri:
            imgs.append((uri, fname))
        else:
            meta_fmt = _format_attach_meta(meta)
            meta_html = f'<span class="attach-meta">{esc(meta_fmt)}</span>' if meta_fmt else ""
            short_p = clean_val if clean_val.startswith(("data:", "http://", "https://")) else _short_path(clean_val)
            chips.append(
                f'<div class="attach-chip" title="{esc(short_p)}">'
                f'<span class="attach-ico">{_ICONS["file"]}</span>'
                f'<span class="attach-name">{esc(fname)}</span>'
                f'{meta_html}'
                f'</div>'
            )

    out = []
    if imgs:
        thumb_imgs = "".join(
            f'<img class="pill-thumb" src="{esc(u)}" alt="{esc(fn)}" loading="lazy">'
            for u, fn in imgs
        )
        n = len(imgs)
        label_txt = f"{n} image" if n == 1 else f"{n} images"
        out.append(
            f'<button class="img-pill" type="button" onclick="openGallery(this, 0)" title="Tap to view {esc(label_txt)}">'
            f'<span class="pill-ico">{_ICONS["image"]}</span>'
            f'<span class="pill-label">{esc(label_txt)}</span>'
            f'<span class="pill-chev">{_ICONS["chev"]}</span>'
            f'<span class="pill-data" hidden>{thumb_imgs}</span>'
            f'</button>'
        )
    if chips:
        out.append(f'<div class="attach-list">{"".join(chips)}</div>')
    return "\n".join(out)


_ICONS = {
    "check": '<svg viewBox="0 0 16 16" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 8.5l3.5 3.5 7.5-7.5"/></svg>',
    "warn": '<svg viewBox="0 0 16 16" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M8 2.2L1.6 13.4h12.8L8 2.2z"/><path d="M8 6.3v3.4M8 11.7h.01"/></svg>',
    "brain": '<svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M6 12.5h4M6.5 14.2h3M5.2 10.5C3.9 9.7 3.2 8.4 3.2 6.8a4.8 4.8 0 119.6 0c0 1.6-.7 2.9-2 3.7-.4.3-.7.8-.8 1.3H6c-.1-.5-.4-1-.8-1.3z"/></svg>',
    "term": '<svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="1.8" y="2.5" width="12.4" height="11" rx="2.2"/><path d="M4.6 6.2L7 8.2 4.6 10.2M8.4 10.2h3"/></svg>',
    "file": '<svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M9.5 1.8H4.2a1.4 1.4 0 00-1.4 1.4v9.6a1.4 1.4 0 001.4 1.4h7.6a1.4 1.4 0 001.4-1.4V5.5L9.5 1.8z"/><path d="M9.5 1.8v3.7h3.7"/></svg>',
    "edit": '<svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M11.6 2.2l2.2 2.2-7.8 7.8-2.9.7.7-2.9 7.8-7.8z"/></svg>',
    "image": '<svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2.5" width="12" height="11" rx="2"/><circle cx="5.7" cy="6" r="1.1"/><path d="M2.5 11.8l3.2-3.1 2.4 2.3 2.1-2 3.3 2.8"/></svg>',
    "tool": '<svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M9.8 2.4a3.6 3.6 0 00-4.6 4.6L2.2 10l2.8 2.8 3-3a3.6 3.6 0 004.6-4.6l-2 2-1.8-.4-.4-1.8 2-2z"/></svg>',
    "sys": '<svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="8" r="5.8"/><path d="M8 7.2v3.6M8 5h.01"/></svg>',
    "chev": '<svg viewBox="0 0 16 16" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3.5l4.5 4.5L6 12.5"/></svg>',
}


def _render_slash_cmd(text):
    m = re.match(r"^(/\S+)(\s+.*)?$", text.strip(), re.DOTALL)
    if not m:
        return esc(maybe_redact(text))
    cmd, rest = m.group(1), m.group(2) or ""
    return f'<span class="cmd-name">{esc(cmd)}</span>{esc(maybe_redact(rest))}'


def render_user_turn_html(turn_num, when, raw, embedder, extra_media_html="", extra_attachments=None):
    clean_prompt, harness_ctx, cmds = parse_user_input(raw)
    all_attachments = list(extra_attachments or []) + parse_attached_files(raw)
    rendered_att_html = render_user_attachments_html(all_attachments, embedder)
    combined_media_html = "\n".join(x for x in (extra_media_html, rendered_att_html) if x)

    has_visible_content = bool(clean_prompt or cmds or combined_media_html)
    turn_cls = "user-row" if has_visible_content else "user-row meta-only"

    att_names = ", ".join(
        (a.get("name") or os.path.basename(a.get("uri", ""))) if isinstance(a, dict) else os.path.basename(str(a))
        for a in all_attachments
    )
    preview_src = clean_prompt or (" ".join(cmds)) or att_names or "(context)"
    preview = re.sub(r"\s+", " ", preview_src).strip()
    if len(preview) > 48:
        preview = preview[:47] + "…"
    turn_label = f"Turn {turn_num}: {preview}"

    parts = [f'<section id="turn-{turn_num}" class="{turn_cls}" data-turn-label="{esc(turn_label)}">']
    if clean_prompt:
        if clean_prompt.lstrip().startswith("/") and "\n" not in clean_prompt.strip():
            bubble_html = f'<div class="user-cmd">{_render_slash_cmd(clean_prompt)}</div>'
        else:
            bubble_html = markdown_to_html(clean_prompt, embedder)
        parts.append(
            f'<div class="user-bubble" title="User · Turn {turn_num} · {esc(when)}">'
            f'{bubble_html}</div>'
        )
        if combined_media_html:
            parts.append(f'<div class="user-media">{combined_media_html}</div>')
        if when:
            parts.append(f'<div class="user-time">{esc(when)}</div>')
    elif cmds:
        chips = " ".join(f'<div class="user-cmd">{_render_slash_cmd(c)}</div>' for c in cmds)
        parts.append(f'<div class="user-bubble" title="User · Turn {turn_num} · {esc(when)}">{chips}</div>')
        if combined_media_html:
            parts.append(f'<div class="user-media">{combined_media_html}</div>')
        if when:
            parts.append(f'<div class="user-time">{esc(when)}</div>')
    else:
        parts.append(f'<div class="turn-stamp">User · Turn {turn_num} · {esc(when)}</div>')
        if combined_media_html:
            parts.append(f'<div class="user-media">{combined_media_html}</div>')

    if harness_ctx:
        parts.append(
            f'<details class="meta-details user-meta"><summary>Harness Context · Turn {turn_num} · {esc(when)}</summary>'
            f'<pre><code>{highlight_code_html(harness_ctx, lang="xml")}</code></pre></details>'
        )
    parts.append("</section>")
    return "\n".join(parts)


_CODE_INPUT_KEYS = (
    "code",
    "command",
    "CommandLine",
    "content",
    "Content",
    "Target",
    "Replacement",
    "oldString",
    "newString",
    "old_string",
    "new_string",
    "patch",
    "diff",
)
_DIFF_OLD_KEYS = {"Target", "oldString", "old_string"}
_DIFF_NEW_KEYS = {"Replacement", "newString", "new_string"}


def _abbreviate_cmd(cmd_str):
    s = re.sub(r"\s+", " ", cmd_str.strip())
    home = os.path.expanduser("~")
    tmpdir = os.environ.get("TMPDIR", "")
    if tmpdir:
        s = s.replace(tmpdir.rstrip("/") + "/", "$TMPDIR/")
    if home:
        s = s.replace(home.rstrip("/") + "/", "~/")
    s = s.replace("/data/user/0/ai.antigem/files/usr/tmp/", "$TMPDIR/")
    s = s.replace("/data/user/0/ai.antigem/files/home/", "~/")
    return s[:64] + "…" if len(s) > 65 else s


def _extract_tool_path(inp):
    if not isinstance(inp, dict):
        return None
    for k in ("path", "filePath", "Path", "file_path", "TargetFile"):
        v = inp.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return None


def _tool_summary(inp):
    if not isinstance(inp, dict):
        return ""
    cmd = inp.get("command") or inp.get("CommandLine")
    if isinstance(cmd, str) and cmd.strip():
        return _abbreviate_cmd(cmd)
    code = inp.get("code")
    if isinstance(code, str) and code.strip():
        first = next((ln.strip() for ln in code.splitlines() if ln.strip()), "")
        return first[:64] + "…" if len(first) > 65 else first
    path = _extract_tool_path(inp)
    if path:
        sp = os.path.basename(path) or _short_path(path)
        sl, el = inp.get("StartLine"), inp.get("EndLine")
        if sl is not None and el is not None:
            return f"{sp} (lines {sl}-{el})"
        off, lim = inp.get("offset"), inp.get("limit")
        if off is not None and lim is not None:
            return f"{sp} (lines {off}-{int(off) + int(lim)})"
        return sp
    for k in ("prompt", "query", "pattern", "url"):
        val = inp.get(k)
        if isinstance(val, str) and val.strip():
            s = re.sub(r"\s+", " ", val.strip())
            return s[:64] + "…" if len(s) > 65 else s
    return ""


def _tool_verb(name, inp):
    nl = (name or "").lower()
    hint = _tool_summary(inp)
    if nl in ("shell", "bash", "run_command"):
        return "term", "Ran bash", hint
    if nl in ("execute",):
        return "term", "Ran execute", hint
    if nl in ("read", "read_file", "view_file"):
        return "file", "Read file", hint
    if nl in ("edit", "edit_file", "replace_file_content", "multi_replace_file_content"):
        return "edit", "Edited file", hint
    if nl in ("write", "write_file", "write_to_file"):
        return "edit", "Wrote file", hint
    if any(k in nl for k in IMAGE_GEN_TOOLS):
        return "image", "Generated image", hint
    return "tool", name or "tool", hint


def _field_lang(key, tool_name, tool_path):
    if key in ("command", "CommandLine"):
        return "bash"
    if key == "code":
        return "javascript" if "execute" in (tool_name or "").lower() else None
    if key in ("patch", "diff"):
        return "diff"
    return _detect_lang("", path=tool_path)


def _render_tool_input_html(name, inp, tool_path):
    if isinstance(inp, dict):
        code_entries = [
            (k, inp[k])
            for k in _CODE_INPUT_KEYS
            if k in inp and isinstance(inp[k], str) and ("\n" in inp[k] or len(inp[k]) > 80 or k in ("command", "CommandLine", "code"))
        ]
        if code_entries:
            code_keys = {k for k, _ in code_entries}
            meta = {k: v for k, v in inp.items() if k not in code_keys}
            chunks = []
            total_lines = 0
            total_chars = 0
            if meta:
                kv_items = []
                for k, v in meta.items():
                    v_str = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
                    kv_items.append(f'<span class="kv-chip"><span class="kv-k">{esc(k)}:</span> <code>{esc(maybe_redact(v_str))}</code></span>')
                chunks.append(f'<div class="kv-row">{"".join(kv_items)}</div>')
            for k, val in code_entries:
                total_lines += val.count("\n") + 1
                total_chars += len(val)
                flang = _field_lang(k, name, tool_path)
                hl = highlight_code_html(val, lang=flang, path=tool_path)
                diff_cls = " diff-old" if k in _DIFF_OLD_KEYS else (" diff-new" if k in _DIFF_NEW_KEYS else "")
                chunks.append(
                    f'<div class="code-field{diff_cls}">'
                    f'<div class="field-label">{esc(k)}</div>'
                    f'<div class="code-wrap">'
                    f'<button class="copy-btn" type="button" onclick="copyCode(this)">Copy</button>'
                    f'<pre><code>{hl}</code></pre>'
                    f'</div></div>'
                )
            return "\n".join(chunks), total_lines, total_chars

        inp_str = json.dumps(inp, indent=2, ensure_ascii=False)
        hl_inp = highlight_code_html(inp_str, lang="json")
    else:
        inp_str = str(inp)
        hl_inp = highlight_code_html(inp_str, allow_cli=True)

    lines = inp_str.count("\n") + 1
    chars = len(inp_str)
    html_block = (
        f'<div class="code-wrap">'
        f'<button class="copy-btn" type="button" onclick="copyCode(this)">Copy</button>'
        f'<pre><code>{hl_inp}</code></pre></div>'
    )
    return html_block, lines, chars


def _is_error_output(status_label, body):
    sl = (status_label or "").lower()
    if "error" in sl or "failed" in sl:
        return True
    m = re.search(r"\bexit\s+(-?\d+)", sl)
    if m and m.group(1) != "0":
        return True
    if body:
        head = body.lstrip()[:160].lower()
        if head.startswith(("zsh:", "bash:", "sh:", "traceback", "error:", "fatal:", "http 4", "http 5")):
            return True
    return False


def render_thought_row(think_txt, embedder):
    first_line = next((ln.strip() for ln in think_txt.splitlines() if ln.strip()), "")
    preview = re.sub(r"\s+", " ", maybe_redact(first_line))
    if len(preview) > 78:
        preview = preview[:77] + "…"
    prev_html = f'<span class="trace-preview">· {esc(preview)}</span>' if preview else ""
    body_html = markdown_to_html(think_txt, embedder)
    row_html = (
        f'<details class="trace-row thought-row">'
        f'<summary class="trace-summary">'
        f'<span class="trace-chev">{_ICONS["chev"]}</span>'
        f'<span class="trace-ico brain">{_ICONS["brain"]}</span>'
        f'<span class="trace-label">Thinking process</span>'
        f'{prev_html}'
        f'</summary>'
        f'<div class="trace-body thinking-body">{body_html}</div>'
        f'</details>'
    )
    return row_html, f"Thought: {preview}" if preview else "Thinking process"


def render_sys_row(label, raw_text, lang="xml", allow_cli=True):
    first_line = next((ln.strip() for ln in (raw_text or "").splitlines() if ln.strip()), "")
    preview = re.sub(r"\s+", " ", maybe_redact(first_line))
    if len(preview) > 72:
        preview = preview[:71] + "…"
    prev_html = f'<span class="trace-preview">· {esc(preview)}</span>' if preview else ""
    hl = highlight_code_html(raw_text, lang=lang, allow_cli=allow_cli)
    row_html = (
        f'<details class="trace-row sys-row">'
        f'<summary class="trace-summary">'
        f'<span class="trace-chev">{_ICONS["chev"]}</span>'
        f'<span class="trace-ico sys">{_ICONS["sys"]}</span>'
        f'<span class="trace-label">{esc(label)}</span>'
        f'{prev_html}'
        f'</summary>'
        f'<div class="trace-body"><div class="code-wrap">'
        f'<button class="copy-btn" type="button" onclick="copyCode(this)">Copy</button>'
        f'<pre><code>{hl}</code></pre></div></div>'
        f'</details>'
    )
    return row_html, f"{label}: {preview}" if preview else label


def render_tool_row(name, inp, body, status_label, embedder, skip_images=False):
    is_err = _is_error_output(status_label, body)
    ico_key, verb, hint = _tool_verb(name, inp)
    hint_red = maybe_redact(hint) if hint else ""
    hint_html = f'<span class="trace-preview">{esc(hint_red)}</span>' if hint_red else ""

    exit_m = re.search(r"\bexit\s+(-?\d+)", status_label or "", re.IGNORECASE)
    if exit_m:
        code_num = exit_m.group(1)
        badge_cls = "exit-badge ok" if code_num == "0" and not is_err else "exit-badge err"
        badge_html = f'<span class="{badge_cls}">exit {esc(code_num)}</span>'
    elif is_err:
        badge_html = '<span class="exit-badge err">failed</span>'
    elif status_label and status_label != "completed":
        badge_html = f'<span class="trace-status">{esc(status_label)}</span>'
    else:
        badge_html = ""

    tool_path = _extract_tool_path(inp)
    nl = (name or "").lower()

    if nl in ("shell", "bash", "run_command") and isinstance(inp, dict) and (inp.get("command") or inp.get("CommandLine")):
        cmd_raw = inp.get("command") or inp.get("CommandLine") or ""
        cmd_hl = highlight_code_html(f"$ {cmd_raw.strip()}", lang="bash")
        if body:
            out_hl = highlight_code_html(body, path=tool_path, allow_cli=True)
            out_block = (
                f'<div class="code-wrap term-out">'
                f'<button class="copy-btn" type="button" onclick="copyCode(this)">Copy</button>'
                f'<pre><code>{out_hl}</code></pre></div>'
            )
        else:
            out_block = '<div class="term-empty">(no output)</div>'
        body_inner = (
            f'<div class="term-card{" err" if is_err else ""}">'
            f'<div class="code-wrap term-cmd">'
            f'<button class="copy-btn" type="button" onclick="copyCode(this)">Copy</button>'
            f'<pre><code>{cmd_hl}</code></pre></div>'
            f'{out_block}'
            f'</div>'
        )
    elif nl in ("read", "read_file", "view_file", "write", "write_file", "write_to_file", "edit", "edit_file", "replace_file_content", "multi_replace_file_content") and tool_path:
        fname = os.path.basename(tool_path) or _short_path(tool_path)
        inp_html, _, _ = _render_tool_input_html(name, inp, tool_path)
        parts_inner = [f'<div class="file-card"><div class="file-card-head"><span class="file-title">File: {esc(fname)}</span><span class="file-path">{esc(_short_path(tool_path))}</span></div>']
        if nl not in ("read", "read_file", "view_file"):
            parts_inner.append(inp_html)
        if body:
            out_hl = highlight_code_html(body, path=tool_path, allow_cli=True)
            parts_inner.append(
                f'<div class="code-wrap file-out">'
                f'<button class="copy-btn" type="button" onclick="copyCode(this)">Copy</button>'
                f'<pre><code>{out_hl}</code></pre></div>'
            )
        parts_inner.append("</div>")
        body_inner = "\n".join(parts_inner)
    else:
        inp_html, inp_lines, inp_chars = _render_tool_input_html(name, inp, tool_path)
        inp_open = "" if (inp_lines > 12 or inp_chars > 900) else " open"
        inp_label = '<span class="io-pill in">Input</span>' + (f' <span class="io-meta">({inp_lines} lines)</span>' if inp_lines > 12 else "")
        inner_blocks = [f'<details{inp_open} class="tool-io tool-in"><summary>{inp_label}</summary>{inp_html}</details>']
        if body:
            out_lines = body.count("\n") + 1
            out_chars = len(body)
            out_open = "" if (out_lines > 18 or out_chars > 1400) else " open"
            out_cls = "tool-io tool-out tool-err" if is_err else "tool-io tool-out"
            pill_cls = "io-pill err" if is_err else "io-pill out"
            out_label = f'<span class="{pill_cls}">Output</span>' + (f' <span class="io-meta">({out_lines} lines)</span>' if out_lines > 18 else "")
            hl_out = highlight_code_html(body, path=tool_path, allow_cli=True)
            inner_blocks.append(
                f'<details{out_open} class="{out_cls}"><summary>{out_label}</summary>'
                f'<div class="code-wrap">'
                f'<button class="copy-btn" type="button" onclick="copyCode(this)">Copy</button>'
                f'<pre><code>{hl_out}</code></pre></div></details>'
            )
        else:
            inner_blocks.append('<div class="tool-empty">Output — <em>(no output)</em></div>')
        body_inner = "\n".join(inner_blocks)

    promoted_media = []
    if not skip_images:
        media_html = render_tool_images_html(name, inp, body, embedder)
        if media_html:
            figs = re.findall(r'<figure class="media-card">.*?</figure>', media_html, re.DOTALL)
            promoted_media.extend(figs)
            rest_media = re.sub(r'<figure class="media-card">.*?</figure>', '', media_html, flags=re.DOTALL).strip()
            if rest_media:
                body_inner += "\n" + rest_media

    ico_cls = "err" if is_err else ico_key
    row_html = (
        f'<details class="trace-row tool-row{" is-err" if is_err else ""}">'
        f'<summary class="trace-summary">'
        f'<span class="trace-chev">{_ICONS["chev"]}</span>'
        f'<span class="trace-ico {ico_cls}">{_ICONS[ico_key]}</span>'
        f'<span class="trace-label">{esc(verb)}</span>'
        f'{hint_html}'
        f'{badge_html}'
        f'</summary>'
        f'<div class="trace-body">{body_inner}</div>'
        f'</details>'
    )
    preview_str = f"{verb}: {hint_red}" if hint_red else verb
    return row_html, promoted_media, is_err, preview_str


def _format_stats_pill(stats, has_visible=True):
    if not stats:
        return ""
    inp_tok = stats.get("input", 0) or 0
    out_tok = stats.get("output", 0) or 0
    cache_tok = stats.get("cache_read", 0) or 0
    if not has_visible and inp_tok == 0 and out_tok == 0 and cache_tok == 0:
        return ""

    chips = []
    total_ctx = inp_tok + cache_tok
    if inp_tok:
        chips.append(f'<span class="stat-item in" title="Input tokens">&#128229; {_fmt_k(inp_tok)}</span>')
    if out_tok:
        chips.append(f'<span class="stat-item out" title="Output tokens">&#128228; {_fmt_k(out_tok)}</span>')
    if total_ctx:
        pct = int(round((cache_tok / total_ctx) * 100)) if cache_tok else 0
        pct_s = f" ({pct}%)" if pct else ""
        chips.append(f'<span class="stat-item ctx" title="Context tokens (cache hit)">&#9889; {_fmt_k(total_ctx)}{pct_s}</span>')
    dur = stats.get("duration")
    if dur and dur > 0:
        chips.append(f'<span class="stat-item dur" title="Step duration">&#9201; {_fmt_duration(dur)}</span>')
    when = stats.get("when") or ""
    if when:
        short_t = when.split(" ")[-1] if " " in when else when
        chips.append(f'<span class="stat-time" title="{esc(when)}">{esc(short_t)}</span>')
    model = stats.get("model") or ""
    if model:
        short_m = _short_model_name(model)
        chips.append(f'<span class="stat-model" title="{esc(model)}">{esc(short_m)}</span>')
    if not chips:
        return ""
    return f'<div class="stats-pill">{"".join(chips)}</div>'


def render_assistant_turn_html(turn_state):
    traces = turn_state["traces"]
    chats = turn_state["chats"]
    media_cards = turn_state["media_cards"]
    unknown_parts = turn_state["unknown_parts"]
    stats = turn_state["stats"]

    thought_count = sum(1 for k, _, _, _ in traces if k == "thought")
    tool_count = sum(1 for k, _, _, _ in traces if k == "tool")
    fail_count = sum(1 for k, _, _, err in traces if k == "tool" and err)

    out = []
    has_visible = bool(chats or media_cards)
    cls = "assistant-turn" if has_visible else "assistant-turn meta-only"
    out.append(f'<section class="{cls}">')

    if tool_count > 0 or thought_count > 1 or len(traces) > 1:
        dur_s = _fmt_duration(turn_state.get("duration"))
        summary_bits = []
        if dur_s:
            summary_bits.append(f"Worked {dur_s}")
        else:
            summary_bits.append("Worked")
        if tool_count:
            summary_bits.append(f"{tool_count} tool call" + ("s" if tool_count != 1 else ""))
        if thought_count:
            summary_bits.append(f"{thought_count} thought" + ("s" if thought_count != 1 else ""))
        if fail_count:
            summary_bits.append(f'<span class="work-fail">{fail_count} failed</span>')
        title_html = " · ".join(summary_bits)

        last_preview = next((p for _, _, p, _ in reversed(traces) if p), "")
        prev_html = f'<div class="work-preview">{esc(last_preview)}</div>' if last_preview else ""
        ico_html = (
            f'<span class="work-icon err">{_ICONS["warn"]}</span>'
            if fail_count
            else f'<span class="work-icon ok">{_ICONS["check"]}</span>'
        )
        traces_html = "\n".join(h for _, h, _, _ in traces)
        out.append(
            f'<details class="work-group{" has-err" if fail_count else ""}">'
            f'<summary class="work-summary">{ico_html}'
            f'<div class="work-meta"><div class="work-title">{title_html}</div>{prev_html}</div>'
            f'<span class="work-chev">{_ICONS["chev"]}</span></summary>'
            f'<div class="work-body">{traces_html}</div>'
            f'</details>'
        )
    elif len(traces) == 1:
        out.append(traces[0][1])

    for u in unknown_parts:
        out.append(u)

    joined_chats = "\n".join(chats)
    for fig in media_cards:
        src_m = re.search(r'src="([^"]{1,80})', fig)
        if src_m and src_m.group(1) in joined_chats:
            continue
        out.append(fig)

    for c in chats:
        out.append(f'<div class="assistant-prose">{c}</div>')

    pill = _format_stats_pill(stats, has_visible=has_visible)
    if pill:
        out.append(pill)

    out.append("</section>")
    return "\n".join(out)


def _new_turn_state():
    return {
        "traces": [],
        "chats": [],
        "media_cards": [],
        "unknown_parts": [],
        "start_ts": None,
        "end_ts": None,
        "duration": None,
        "stats": None,
    }


def _flush_turn(turn_state, blocks):
    if not turn_state:
        return
    if turn_state["traces"] or turn_state["chats"] or turn_state["media_cards"] or turn_state["unknown_parts"]:
        if turn_state["start_ts"] is not None and turn_state["end_ts"] is not None:
            turn_state["duration"] = max(0.0, turn_state["end_ts"] - turn_state["start_ts"])
        if turn_state["stats"] is not None and turn_state["duration"] is not None:
            turn_state["stats"]["duration"] = turn_state["duration"]
        blocks.append(render_assistant_turn_html(turn_state))
