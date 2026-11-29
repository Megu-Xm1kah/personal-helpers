"""Self-contained HTML transcript exporter.

Split out of the former 3,109-line ``export-html.py`` monolith. The public API
below is stable: ``export-html.py`` re-exports every name for backward
compatibility, so existing CLI calls and importlib consumers keep working.
"""

from .markdown import markdown_to_html, render_inline_md
from .media_paths import (
    IMAGE_EXTS,
    IMAGE_GEN_TOOLS,
    MIME_MAP,
    ANDROID_SHORTCUTS,
    InlineImageEmbedder,
    default_filename,
    extract_image_paths_from_obj,
    format_iso_local,
    is_dir_token,
    normalize_android_path,
    render_tool_images_html,
    resolve_out_path,
    slugify,
    ts,
)
from .security import (
    esc,
    highlight_code_html,
    is_redact_enabled,
    maybe_redact,
    set_redact_secrets,
)
from .sources import (
    export_antigravity,
    export_opencode,
    find_antigravity_transcript,
    get_antigravity_title,
)
from .template import wrap_html_document
from .turn_renderer import (
    parse_user_input,
    render_assistant_turn_html,
    render_sys_row,
    render_thought_row,
    render_tool_row,
    render_user_turn_html,
)

__all__ = [
    "ANDROID_SHORTCUTS",
    "IMAGE_EXTS",
    "IMAGE_GEN_TOOLS",
    "MIME_MAP",
    "esc",
    "maybe_redact",
    "is_redact_enabled",
    "set_redact_secrets",
    "highlight_code_html",
    "ts",
    "format_iso_local",
    "slugify",
    "default_filename",
    "normalize_android_path",
    "resolve_out_path",
    "is_dir_token",
    "InlineImageEmbedder",
    "extract_image_paths_from_obj",
    "render_tool_images_html",
    "render_inline_md",
    "markdown_to_html",
    "parse_user_input",
    "render_user_turn_html",
    "render_thought_row",
    "render_sys_row",
    "render_tool_row",
    "render_assistant_turn_html",
    "wrap_html_document",
    "export_opencode",
    "get_antigravity_title",
    "find_antigravity_transcript",
    "export_antigravity",
]
