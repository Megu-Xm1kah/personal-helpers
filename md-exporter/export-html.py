#!/usr/bin/env python3
"""CLI entrypoint for the self-contained HTML transcript exporter.

Thin wrapper around the ``html_exporter`` package. This file stays at its
original path so existing commands (``python3 ~/helpers/md-exporter/export-html.py ...``)
and external callers that import symbols from it keep working unchanged.
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from html_exporter import (  # noqa: E402  (deliberate re-exports, sys.path set above)
    ANDROID_SHORTCUTS,
    IMAGE_EXTS,
    IMAGE_GEN_TOOLS,
    MIME_MAP,
    InlineImageEmbedder,
    default_filename,
    esc,
    export_antigravity,
    export_opencode,
    extract_image_paths_from_obj,
    find_antigravity_transcript,
    format_iso_local,
    get_antigravity_title,
    highlight_code_html,
    is_dir_token,
    is_redact_enabled,
    markdown_to_html,
    maybe_redact,
    normalize_android_path,
    parse_user_input,
    render_assistant_turn_html,
    render_inline_md,
    render_sys_row,
    render_thought_row,
    render_tool_images_html,
    render_tool_row,
    render_user_turn_html,
    resolve_out_path,
    set_redact_secrets,
    slugify,
    ts,
    wrap_html_document,
)
from html_exporter import security as _security  # noqa: E402

# Module-level mirror for callers that inspect export-html.REDACT_SECRETS directly.
# main() keeps this and html_exporter.security.REDACT_SECRETS in sync.
REDACT_SECRETS = _security.REDACT_SECRETS


def main():
    global REDACT_SECRETS
    REDACT_SECRETS = True
    _security.set_redact_secrets(True)
    args = sys.argv[1:]
    if any(a in ("-h", "--help") for a in args):
        print("Usage: export-html.py [--cid <id> | --sid <id>] [--no-redact] [output_dir_or_file.html]")
        return

    explicit_cid = None
    explicit_sid = None
    positional = []

    i = 0
    while i < len(args):
        if args[i] in ("--cid", "-c") and i + 1 < len(args):
            explicit_cid = args[i + 1]
            i += 2
        elif args[i] in ("--sid", "-s") and i + 1 < len(args):
            explicit_sid = args[i + 1]
            i += 2
        elif args[i] == "--redact":
            REDACT_SECRETS = True
            _security.set_redact_secrets(True)
            i += 1
        elif args[i] in ("--no-redact", "--raw"):
            REDACT_SECRETS = False
            _security.set_redact_secrets(False)
            i += 1
        else:
            positional.append(args[i])
            i += 1

    out_path = None
    if len(positional) == 1:
        out_path = positional[0]
    elif len(positional) > 1:
        dir_toks = [tok for tok in positional if is_dir_token(tok)]
        lower_toks = [t.lower() for t in positional]

        custom_name = None
        if "as" in lower_toks:
            idx = len(lower_toks) - 1 - lower_toks[::-1].index("as")
            if idx + 1 < len(positional):
                custom_name = positional[idx + 1]

        if dir_toks and custom_name:
            ext = os.path.splitext(custom_name)[1].lower()
            fname = custom_name if ext in (".html", ".htm") else f"{custom_name}.html"
            out_path = os.path.join(normalize_android_path(dir_toks[-1]), fname)
        elif dir_toks:
            out_path = dir_toks[-1]
        elif custom_name:
            out_path = custom_name
        else:
            html_toks = [tok for tok in positional if tok.lower().endswith((".html", ".htm"))]
            if html_toks:
                out_path = html_toks[-1]

    sid = os.environ.get("OPENCODE_SESSION_ID", "")
    if explicit_sid:
        export_opencode(explicit_sid, out_path)
    elif explicit_cid:
        if explicit_cid.startswith("ses_"):
            export_opencode(explicit_cid, out_path)
        else:
            export_antigravity(explicit_cid, out_path)
    elif sid and sid != "__SESSION_ID__":
        export_opencode(sid, out_path)
    else:
        export_antigravity(os.environ.get("ANTIGRAVITY_CONVERSATION_ID"), out_path)


if __name__ == "__main__":
    main()
