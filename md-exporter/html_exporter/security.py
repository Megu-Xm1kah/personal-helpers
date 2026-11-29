"""Security primitives: HTML escaping, secret redaction, and syntax highlighting."""
import html
import json
import os
import re


def esc(text):
    return html.escape(str(text or ""), quote=True)


REDACT_SECRETS = True


def set_redact_secrets(enabled):
    """Canonical setter: keeps the single source of truth in this module."""
    global REDACT_SECRETS
    REDACT_SECRETS = bool(enabled)


def is_redact_enabled():
    """Canonical getter: always reads the live module global, never a copy."""
    return bool(REDACT_SECRETS)


try:
    from pygments import highlight as _pyg_highlight
    from pygments.lexers import get_lexer_by_name as _pyg_get_lexer
    from pygments.formatters import HtmlFormatter as _PygHtmlFormatter

    _HAS_PYGMENTS = True
    _PYG_FMT = _PygHtmlFormatter(nowrap=True)
except Exception:
    _HAS_PYGMENTS = False
    _PYG_FMT = None

_PREFIX_SECRET_RE = re.compile(
    r"(?<![A-Za-z0-9_/-])("
    r"sk-(?:proj-|live-|test-|nano-|ant-|or-v1-|svcacct-)?[A-Za-z0-9_-]{16,}"
    r"|AIza[0-9A-Za-z_-]{25,}"
    r"|gsk_[A-Za-z0-9]{20,}"
    r"|xai-[A-Za-z0-9_-]{20,}"
    r"|gh[pousr]_[A-Za-z0-9]{20,}"
    r"|github_pat_[A-Za-z0-9_]{25,}"
    r"|AKIA[0-9A-Z]{16}"
    r"|xox[baprs]-[0-9A-Za-z-]{16,}"
    r"|eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"
    r")"
)
_BEARER_RE = re.compile(r"(\bBearer\s+)([A-Za-z0-9._~+/=-]{16,})")
_ASSIGN_SECRET_RE = re.compile(
    r"""(["']?[A-Za-z0-9_-]*(?:api_?key|secret_?key|access_?token|auth_?token|private_?key|password|passwd|x-api-key)["']?\s*[:=]\s*["'])([A-Za-z0-9._~+/=-]{12,})(["'])""",
    re.IGNORECASE,
)
_PLACEHOLDER_VAL_RE = re.compile(r"^(?:your[_-]|example|changeme|placeholder|redacted|dummy|\*+|•+|x+)$", re.IGNORECASE)

_KNOWN_PREFIXES = (
    "sk-or-v1-",
    "sk-proj-",
    "sk-nano-",
    "sk-ant-",
    "sk-live-",
    "sk-test-",
    "github_pat_",
    "sk-",
    "AIza",
    "gsk_",
    "xai-",
    "ghp_",
    "gho_",
    "ghu_",
    "ghs_",
    "ghr_",
    "AKIA",
    "eyJ",
)


def _mask_secret(raw):
    if "••••" in raw or _PLACEHOLDER_VAL_RE.match(raw):
        return raw
    tail = raw[-4:] if len(raw) > 8 else ""
    for pref in _KNOWN_PREFIXES:
        if raw.startswith(pref):
            return f"{pref}••••{tail}"
    head = raw[:3] if len(raw) > 8 else ""
    return f"{head}••••{tail}" if head else "••••"


def _scan_and_redact(text, use_placeholders=False):
    if not text or not REDACT_SECRETS:
        return text, {}

    placeholders = {}

    def record(raw_val):
        if raw_val.startswith("__AGYREDACT") or "••••" in raw_val or _PLACEHOLDER_VAL_RE.match(raw_val):
            return raw_val
        masked = _mask_secret(raw_val)
        if use_placeholders:
            key = f"__AGYREDACT{len(placeholders)}__"
            placeholders[key] = masked
            return key
        return masked

    out = str(text)
    out = _PREFIX_SECRET_RE.sub(lambda m: record(m.group(1)), out)
    out = _BEARER_RE.sub(lambda m: m.group(1) + record(m.group(2)), out)
    out = _ASSIGN_SECRET_RE.sub(lambda m: m.group(1) + record(m.group(2)) + m.group(3), out)
    return out, placeholders


def maybe_redact(text):
    out, _ = _scan_and_redact(text, use_placeholders=False)
    return out


_EXT_LANG_MAP = {
    ".py": "python",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".jsx": "jsx",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".sh": "bash",
    ".bash": "bash",
    ".zsh": "bash",
    ".json": "json",
    ".jsonl": "json",
    ".html": "html",
    ".htm": "html",
    ".svg": "xml",
    ".xml": "xml",
    ".css": "css",
    ".md": "markdown",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
    ".sql": "sql",
    ".kt": "kotlin",
    ".kts": "kotlin",
    ".java": "java",
    ".go": "go",
    ".rs": "rust",
    ".c": "c",
    ".cpp": "cpp",
}

_LANG_ALIASES = {
    "py": "python",
    "js": "javascript",
    "ts": "typescript",
    "sh": "bash",
    "zsh": "bash",
    "shell": "bash",
    "yml": "yaml",
    "svg": "xml",
    "antigem": "xml",
}

_FALLBACK_CODE_RE = re.compile(
    r"(?P<c1>#[^\n]*|//[^\n]*|/\*[\s\S]*?\*/)"
    r"|(?P<s2>\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*')"
    r"|(?P<k>\b(?:def|class|return|import|from|as|if|elif|else|for|while|try|except|finally|with|async|await|const|let|var|function|export|true|false|null|True|False|None|and|or|not|in)\b)"
    r"|(?P<mi>\b\d+(?:\.\d+)?\b)"
)

_CLI_LOG_RE = re.compile(
    r"(?P<url>https?://[^\s<>\"']+)"
    r"|(?P<path>(?:~|/data|/sdcard|/usr|/etc|/var|/home)[\w./-]+)"
    r"|(?P<err>\b(?:error|failed|fatal|traceback|exception|bad interpreter|permission denied|not found|HTTP [45]\d\d|exit [1-9]\d*)\b)"
    r"|(?P<ok>\b(?:completed|success(?:fully)?|wrote|embedded|created|saved|passed|exit 0)\b)"
    r"|(?P<flag>(?<!\w)--?[A-Za-z0-9][A-Za-z0-9_-]*)"
    r"|(?P<num>\b\d+(?:\.\d+)?(?:\s?(?:bytes|KB|MB|GB|ms|s))?\b)",
    re.IGNORECASE,
)

_LINE_NUM_RE = re.compile(r"^(\s*\d+[:|]\s?)(.*)$")


def _detect_lang(text, lang=None, path=None):
    if lang:
        norm = lang.strip().lower()
        return _LANG_ALIASES.get(norm, norm)
    if path:
        ext = os.path.splitext(path.strip())[1].lower()
        if ext in _EXT_LANG_MAP:
            return _EXT_LANG_MAP[ext]
    s = (text or "").lstrip()
    if s.startswith(("{", "[")):
        try:
            json.loads(text)
            return "json"
        except Exception:
            if re.match(r'^[\[{]\s*"[^"]+"\s*:', s):
                return "json"
    if s.startswith("<") and ">" in s[:160]:
        if re.match(r"^<(?:!DOCTYPE|html|svg|xml|antigem|background|div|section|details)\b", s, re.IGNORECASE):
            return "xml"
    return None


def _highlight_raw(text, lang=None):
    if lang and _HAS_PYGMENTS:
        try:
            lexer = _pyg_get_lexer(lang, stripnl=False)
            return _pyg_highlight(text, lexer, _PYG_FMT).rstrip("\n")
        except Exception:
            pass
    if lang:
        def repl(m):
            for cls, val in m.groupdict().items():
                if val is not None:
                    return f'<span class="{cls}">{esc(val)}</span>'
            return ""
        parts = []
        last = 0
        for m in _FALLBACK_CODE_RE.finditer(text):
            if m.start() > last:
                parts.append(esc(text[last : m.start()]))
            parts.append(repl(m))
            last = m.end()
        parts.append(esc(text[last:]))
        return "".join(parts)
    return esc(text)


def _highlight_cli_log(text):
    parts = []
    last = 0
    for m in _CLI_LOG_RE.finditer(text):
        if m.start() > last:
            parts.append(esc(text[last : m.start()]))
        for kind, val in m.groupdict().items():
            if val is not None:
                parts.append(f'<span class="tok-{kind}">{esc(val)}</span>')
                break
        last = m.end()
    parts.append(esc(text[last:]))
    return "".join(parts)


_SPAN_TAG_RE = re.compile(r"(<span\b[^>]*>|</span>)")


def _split_hl_lines_balanced(hl_html):
    """Splits highlighted HTML by newline while keeping <span> tags balanced on every line."""
    out = []
    open_spans = []
    for raw_ln in hl_html.split("\n"):
        prefix = "".join(open_spans)
        for m in _SPAN_TAG_RE.finditer(raw_ln):
            tag = m.group(1)
            if tag == "</span>":
                if open_spans:
                    open_spans.pop()
            else:
                open_spans.append(tag)
        suffix = "</span>" * len(open_spans)
        out.append(f"{prefix}{raw_ln}{suffix}")
    return out


def highlight_code_html(text, lang=None, path=None, allow_cli=False):
    """Redacts secrets, detects line-numbered files or syntax, and returns safe highlighted HTML."""
    clean_text, placeholders = _scan_and_redact(text or "", use_placeholders=True)

    lines = clean_text.splitlines()
    numbered_matches = [_LINE_NUM_RE.match(ln) for ln in lines]
    numbered_count = sum(1 for m in numbered_matches if m)
    is_numbered = len(lines) >= 2 and numbered_count >= max(2, int(len(lines) * 0.6))

    if is_numbered:
        prefixes = [m.group(1).strip() if m else "" for m in numbered_matches]
        max_ln_w = max((len(p) for p in prefixes if p), default=2)
        code_body = "\n".join(m.group(2) if m else ln for m, ln in zip(numbered_matches, lines))
        eff_lang = _detect_lang(code_body, lang=lang, path=path) or "python"
        hl_lines = _split_hl_lines_balanced(_highlight_raw(code_body, eff_lang))
        out_lines = []
        for idx_ln, ln_html in enumerate(hl_lines):
            pref = prefixes[idx_ln] if idx_ln < len(prefixes) else ""
            if pref:
                out_lines.append(
                    f'<span class="code-line"><span class="tok-ln" data-ln="{esc(pref)}"></span>'
                    f'<span class="code-txt">{ln_html}</span></span>'
                )
            else:
                out_lines.append(f'<span class="code-line code-plain">{ln_html}</span>')
        joined = "\n".join(out_lines)
        html_out = f'<span class="code-lines" style="--ln-w:{max_ln_w}ch">{joined}</span>'
    else:
        eff_lang = _detect_lang(clean_text, lang=lang, path=path)
        if eff_lang:
            html_out = _highlight_raw(clean_text, eff_lang)
        elif allow_cli:
            html_out = _highlight_cli_log(clean_text)
        else:
            html_out = esc(clean_text)

    for key, masked in placeholders.items():
        html_out = html_out.replace(
            esc(key),
            f'<span class="tok-redact" title="Redacted secret">{esc(masked)}</span>',
        )
    return html_out



def _format_redact_stats():
    return "ON" if REDACT_SECRETS else "OFF (--no-redact)"


def _print_redact_summary():
    if REDACT_SECRETS:
        print("redaction: ON")
    else:
        print("WARNING: redaction OFF (--no-redact)")
