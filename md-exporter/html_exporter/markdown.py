"""Markdown-to-HTML rendering: inline formatting, lists, tables, fenced code."""
import re

from .security import esc, highlight_code_html, maybe_redact


def render_inline_md(text, embedder):
    """Converts basic inline Markdown (code, bold, italic, strike, links, images) to safe HTML."""
    text = maybe_redact(text)
    placeholders = {}

    def stash(html_snippet):
        key = f"\x00PH{len(placeholders)}\x00"
        placeholders[key] = html_snippet
        return key

    def repl_code(m):
        return stash(f"<code>{esc(m.group(1))}</code>")

    text = re.sub(r"`([^`\n]+)`", repl_code, text)

    def repl_img(m):
        alt = m.group(1) or "image"
        raw_src = m.group(2)
        uri = embedder.to_data_uri(raw_src)
        if uri:
            return stash(
                f'<figure class="media-card">'
                f'<img src="{esc(uri)}" alt="{esc(alt)}" loading="lazy" onclick="openLightbox(this.src, this.alt)">'
                f'<figcaption>{esc(alt)}</figcaption>'
                f'</figure>'
            )
        return stash(f'<span class="missing-asset">[Image: {esc(alt)} ({esc(raw_src)})]</span>')

    text = re.sub(r'!\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)', repl_img, text)

    def repl_link(m):
        label, href = m.group(1), m.group(2)
        h_s = href.strip()
        if re.match(r"^(?:javascript|vbscript)\s*:|^data:\s*text/html\b", h_s, re.IGNORECASE):
            return stash(f'<span class="missing-asset">[Blocked unsafe link: {esc(label)}]</span>')
        if h_s.startswith(("/", "~/", "file://")):
            local_p = h_s[7:] if h_s.startswith("file://") else h_s
            return stash(
                f'<span class="local-link" title="Local path: {esc(local_p)}">'
                f'<code>{esc(label)}</code>'
                f'<button class="path-copy" type="button" data-path="{esc(local_p)}" onclick="copyPath(this)" title="Copy local path">Copy path</button>'
                f'</span>'
            )
        return stash(f'<a href="{esc(href)}" target="_blank" rel="noopener">{esc(label)}</a>')

    text = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', repl_link, text)

    text = esc(text)

    text = re.sub(r"\*\*\*(.+?)\*\*\*", r"<strong><em>\1</em></strong>", text)
    text = re.sub(r"\*\*(.+?)\*\*|__(.+?)__", lambda m: f"<strong>{m.group(1) or m.group(2)}</strong>", text)
    text = re.sub(r"~~(.+?)~~", r"<del>\1</del>", text)
    text = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", text)
    text = re.sub(r"(?<!\w)_([^_\n]+)_(?!\w)", r"<em>\1</em>", text)

    def repl_autolink(m):
        url = m.group(1)
        trail = ""
        while url and url[-1] in ".,;:!?)":
            if url[-1] == ")" and url.count("(") >= url.count(")"):
                break
            trail = url[-1] + trail
            url = url[:-1]
        if not url:
            return m.group(0)
        return f'<a href="{url}" target="_blank" rel="noopener">{url}</a>{trail}'

    text = re.sub(r'(?<!["=])(https?://[^\s<]+)', repl_autolink, text)

    for key, val in placeholders.items():
        text = text.replace(key, val)

    return text


def _render_list_block(lines, start_idx, embedder):
    """Renders nested ul/ol lists starting at start_idx, returning (html, next_idx)."""
    items = []
    i = start_idx
    n = len(lines)
    list_pat = re.compile(r"^(\s*)([-*•]|\d+\.)\s+(.*)$")

    while i < n:
        m = list_pat.match(lines[i])
        if not m:
            break
        indent = len(m.group(1).replace("\t", "  "))
        tag = "ol" if m.group(2)[0].isdigit() else "ul"
        items.append((indent, tag, m.group(3)))
        i += 1

    out = []
    stack = []  # list of (indent, tag)

    def close_to(target_indent):
        while stack and stack[-1][0] > target_indent:
            _, t = stack.pop()
            out.append(f"</li></{t}>")

    for idx_item, (indent, tag, content) in enumerate(items):
        if not stack:
            stack.append((indent, tag))
            out.append(f"<{tag}><li>{render_inline_md(content, embedder)}")
        elif indent > stack[-1][0]:
            stack.append((indent, tag))
            out.append(f"<{tag}><li>{render_inline_md(content, embedder)}")
        else:
            close_to(indent)
            if stack and stack[-1][1] != tag:
                _, old_t = stack.pop()
                out.append(f"</li></{old_t}><{tag}><li>{render_inline_md(content, embedder)}")
                stack.append((indent, tag))
            elif stack:
                out.append(f"</li><li>{render_inline_md(content, embedder)}")
            else:
                stack.append((indent, tag))
                out.append(f"<{tag}><li>{render_inline_md(content, embedder)}")

    while stack:
        _, t = stack.pop()
        out.append(f"</li></{t}>")

    return "".join(out), i


def _is_table_start(lines, idx):
    return (
        "|" in lines[idx]
        and idx + 1 < len(lines)
        and bool(re.match(r"^\|?[\s:-]+\|[\s|:-]*$", lines[idx + 1].strip()))
    )


def markdown_to_html(md_text, embedder):
    """Lightweight, zero-dependency Markdown-to-HTML converter for session transcripts."""
    if not md_text or not md_text.strip():
        return ""

    lines = md_text.splitlines()
    html_parts = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.lstrip()

        if stripped.startswith(("```", "~~~")):
            fence_char = stripped[0]
            fence_len = len(stripped) - len(stripped.lstrip(fence_char))
            lang = stripped[fence_len:].strip()
            code_lines = []
            i += 1
            while i < n:
                s2 = lines[i].lstrip()
                if s2.startswith(fence_char * fence_len) and s2.strip() == fence_char * len(s2.strip()):
                    i += 1
                    break
                code_lines.append(lines[i])
                i += 1
            lang_badge = f'<span class="code-lang">{esc(lang)}</span>' if lang else ""
            code_body = highlight_code_html("\n".join(code_lines), lang=lang or None, allow_cli=True)
            html_parts.append(
                f'<div class="code-wrap">{lang_badge}'
                f'<button class="copy-btn" type="button" onclick="copyCode(this)">Copy</button>'
                f'<pre><code>{code_body}</code></pre></div>'
            )
            continue

        if not stripped:
            i += 1
            continue

        if re.match(r"^(\*{3,}|-{3,}|_{3,})\s*$", stripped):
            html_parts.append("<hr>")
            i += 1
            continue

        hm = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if hm:
            lvl = len(hm.group(1))
            html_parts.append(f"<h{lvl}>{render_inline_md(hm.group(2), embedder)}</h{lvl}>")
            i += 1
            continue

        if stripped.startswith(">"):
            quote_lines = []
            while i < n and lines[i].lstrip().startswith(">"):
                quote_lines.append(re.sub(r"^>\s?", "", lines[i].lstrip()))
                i += 1
            inner = markdown_to_html("\n".join(quote_lines), embedder)
            html_parts.append(f"<blockquote>{inner}</blockquote>")
            continue

        if re.match(r"^([-*•]|\d+\.)\s+", stripped):
            list_html, i = _render_list_block(lines, i, embedder)
            html_parts.append(list_html)
            continue

        if _is_table_start(lines, i):
            header_cells = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows = []
            while i < n and "|" in lines[i].strip() and lines[i].strip():
                row_cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                rows.append(row_cells)
                i += 1
            thead = "<thead><tr>" + "".join(f"<th>{render_inline_md(c, embedder)}</th>" for c in header_cells) + "</tr></thead>"
            tbody_rows = []
            for r in rows:
                tbody_rows.append("<tr>" + "".join(f"<td>{render_inline_md(c, embedder)}</td>" for c in r) + "</tr>")
            html_parts.append(f'<div class="table-wrap"><table>{thead}<tbody>{"".join(tbody_rows)}</tbody></table></div>')
            continue

        para_lines = []
        while i < n:
            cur = lines[i]
            cs = cur.lstrip()
            if (
                not cs
                or cs.startswith(("```", "~~~", "#", ">"))
                or re.match(r"^([-*•]|\d+\.)\s+", cs)
                or re.match(r"^(\*{3,}|-{3,}|_{3,})\s*$", cs)
                or _is_table_start(lines, i)
            ):
                break
            para_lines.append(cur)
            i += 1
        joined = "<br>\n".join(render_inline_md(pl, embedder) for pl in para_lines)
        # Unwrap block <figure> elements so they aren't illegally nested inside <p>
        segments = re.split(r'(<figure class="media-card">.*?</figure>)', joined, flags=re.DOTALL)
        for seg in segments:
            seg_clean = re.sub(r'^(?:\s*<br>\s*)+|(?:\s*<br>\s*)+$', '', seg).strip()
            if not seg_clean:
                continue
            if seg_clean.startswith('<figure class="media-card">'):
                html_parts.append(seg_clean)
            else:
                html_parts.append(f"<p>{seg_clean}</p>")

    return "\n".join(html_parts)
