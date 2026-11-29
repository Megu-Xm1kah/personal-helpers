"""Path/media helpers: Android shortcuts, output paths, formatters, inline image embedding."""
import base64
import datetime
import hashlib
import json
import mimetypes
import os
import re
import shutil
import subprocess
import tempfile

from .security import esc


ANDROID_SHORTCUTS = {
    "download": "/sdcard/Download",
    "downloads": "/sdcard/Download",
    "documents": "/sdcard/Documents",
    "pictures": "/sdcard/Pictures",
    "dcim": "/sdcard/DCIM",
    "sdcard": "/sdcard",
}

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".avif", ".svg")
IMAGE_GEN_TOOLS = {"generate_image", "edit_image", "image_generation", "create_image"}

MIME_MAP = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".bmp": "image/bmp",
    ".avif": "image/avif",
    ".svg": "image/svg+xml",
}


def _short_model_name(model_str):
    if not model_str:
        return ""
    s = str(model_str).strip()
    suffix = ""
    m_var = re.match(r"^(.*?)\s+(\([^)]+\))$", s)
    if m_var:
        s, suffix = m_var.group(1), " " + m_var.group(2)
    m_eff = re.search(r":(?:thinking:)?reasoning-effort/([A-Za-z0-9_-]+)(?::[A-Za-z0-9_-]+)?$", s)
    if m_eff:
        s = s[: m_eff.start()]
        if not suffix:
            suffix = f" ({m_eff.group(1)})"
    leaf = s.split("/")[-1]
    return f"{leaf}{suffix}"


def _format_switch_val(val):
    if isinstance(val, dict):
        mid = val.get("id") or val.get("model") or val.get("name")
        prov = val.get("providerID") or val.get("provider")
        var = val.get("variant")
        if mid:
            mid_s = str(mid)
            base = f"{prov}/{mid_s}" if prov and not mid_s.startswith(f"{prov}/") else mid_s
            if var and var != "default":
                base = f"{base} ({var})"
            return base
        return json.dumps(val, ensure_ascii=False)
    if val is None:
        return ""
    return str(val)


def ts(ms):
    return datetime.datetime.fromtimestamp(ms / 1000).strftime("%Y-%m-%d %H:%M:%S")


def format_iso_local(iso_str):
    if not iso_str:
        return ""
    try:
        dt = datetime.datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        if dt.tzinfo is not None:
            dt = dt.astimezone()
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return iso_str


def slugify(text, max_len=60):
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    if len(s) > max_len:
        s = s[:max_len].rstrip("-")
    return s or "session-transcript"


def default_filename(title=None):
    date_str = datetime.datetime.now().strftime("%Y-%m-%d")
    slug = slugify(title)
    return f"{slug}-{date_str}.html"


def normalize_android_path(p):
    p = p.strip().strip("\"'")
    parts = p.split("/", 1)
    head = parts[0].lower()

    if head in ANDROID_SHORTCUTS:
        base = ANDROID_SHORTCUTS[head]
        p = f"{base}/{parts[1]}" if len(parts) > 1 and parts[1] else base

    if re.match(r"^/sdcard/downloads?(?:/|$)", p, re.IGNORECASE) and os.path.isdir("/sdcard/Download"):
        p = re.sub(r"^/sdcard/downloads?", "/sdcard/Download", p, count=1, flags=re.IGNORECASE)

    return os.path.expanduser(p)


CONFIG_PATH = os.path.expanduser("~/.config/exporthtml/config.json")


def _load_config():
    """Best-effort read of ~/.config/exporthtml/config.json. Never raises."""
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def default_export_dir():
    """Where exports land by default.

    Precedence: $EXPORTHTML_OUT_DIR, then "output_dir" in the config file,
    then ~/exportedconvos.
    """
    env = os.environ.get("EXPORTHTML_OUT_DIR", "").strip()
    if env:
        return normalize_android_path(env)
    cfg_dir = str(_load_config().get("output_dir") or "").strip()
    if cfg_dir:
        return normalize_android_path(cfg_dir)
    return os.path.expanduser("~/exportedconvos")


def resolve_out_path(raw_out_path, title=None):
    default_dir = default_export_dir()
    default_fname = default_filename(title)

    if not raw_out_path:
        return os.path.join(default_dir, default_fname)

    p = normalize_android_path(raw_out_path)
    has_slash = "/" in p or os.sep in p
    ext = os.path.splitext(p)[1].lower()

    # Case 1: Bare filename without directory (e.g. "bro" or "bro.html") -> ~/exportedconvos/bro.html
    if not has_slash and not p.startswith("."):
        fname = p if ext in (".html", ".htm") else f"{p}.html"
        return os.path.join(default_dir, fname)

    # Case 2: Directory target (e.g. "/sdcard/Download", "~/notes") -> <dir>/<slug>-YYYY-MM-DD.html
    if p.endswith(("/", os.sep)) or os.path.isdir(p) or ext == "":
        return os.path.join(p.rstrip("/" + os.sep), default_fname)

    # Case 3: Full path with filename
    if ext not in (".html", ".htm"):
        p = os.path.splitext(p)[0] + ".html"
    return p


def is_dir_token(tok):
    head = tok.strip("\"'").split("/", 1)[0].lower()
    return (
        "/" in tok
        or tok.startswith(("~", "."))
        or head in ANDROID_SHORTCUTS
    )


class InlineImageEmbedder:
    """Encodes local images and SVGs into cached base64 data URIs, shrinking raster images via ffmpeg."""

    def __init__(self, max_dim=1024, webp_quality=65):
        self.max_dim = max_dim
        self.webp_quality = webp_quality
        self.has_ffmpeg = shutil.which("ffmpeg") is not None
        self._cache_by_path = {}
        self._cache_by_hash = {}
        self.embedded_count = 0
        self.embedded_names = []
        self.raw_bytes_total = 0
        self.embedded_bytes_total = 0

    def _compress_with_ffmpeg(self, abs_src, ext, orig_raw):
        if not self.has_ffmpeg or ext in (".svg", ".gif"):
            return None
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                out_webp = os.path.join(tmpdir, "compressed.webp")
                vf = (
                    f"scale='min({self.max_dim},iw)':'min({self.max_dim},ih)':"
                    f"force_original_aspect_ratio=decrease:flags=lanczos"
                )
                cmd = [
                    "ffmpeg",
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    abs_src,
                    "-vf",
                    vf,
                    "-c:v",
                    "libwebp",
                    "-q:v",
                    str(self.webp_quality),
                    "-compression_level",
                    "6",
                    out_webp,
                ]
                proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=25)
                if proc.returncode == 0 and os.path.isfile(out_webp) and os.path.getsize(out_webp) > 0:
                    with open(out_webp, "rb") as f:
                        comp_bytes = f.read()
                    if len(comp_bytes) < len(orig_raw):
                        return comp_bytes, "image/webp"
        except Exception:
            pass
        return None

    def to_data_uri(self, src_path):
        if not src_path:
            return None
        clean = src_path.strip().strip("\"'")
        if clean.startswith("data:image/"):
            return clean
        if clean.startswith(("http://", "https://")):
            return clean

        expanded = os.path.expanduser(clean)
        ext = os.path.splitext(expanded)[1].lower()
        if ext not in IMAGE_EXTS or not os.path.isfile(expanded):
            return None

        abs_src = os.path.abspath(expanded)
        if abs_src in self._cache_by_path:
            return self._cache_by_path[abs_src]

        try:
            with open(abs_src, "rb") as f:
                orig_raw = f.read()
        except Exception:
            return None

        digest = hashlib.md5(orig_raw).hexdigest()
        if digest in self._cache_by_hash:
            self._cache_by_path[abs_src] = self._cache_by_hash[digest]
            return self._cache_by_hash[digest]

        compressed = self._compress_with_ffmpeg(abs_src, ext, orig_raw)
        if compressed is not None:
            payload_bytes, mime = compressed
        else:
            payload_bytes = orig_raw
            mime = MIME_MAP.get(ext) or mimetypes.guess_type(abs_src)[0] or "image/png"

        b64 = base64.b64encode(payload_bytes).decode("ascii")
        uri = f"data:{mime};base64,{b64}"

        self._cache_by_path[abs_src] = uri
        self._cache_by_hash[digest] = uri
        self.embedded_count += 1
        self.embedded_names.append(os.path.basename(abs_src))
        self.raw_bytes_total += len(orig_raw)
        self.embedded_bytes_total += len(payload_bytes)
        return uri


def extract_image_paths_from_obj(obj):
    found = []
    if isinstance(obj, str):
        for m in re.findall(r"(?:~|/)[\w./-]+\.(?:png|jpe?g|webp|gif|bmp|avif|svg)", obj, re.IGNORECASE):
            found.append(m)
    elif isinstance(obj, dict):
        for v in obj.values():
            found.extend(extract_image_paths_from_obj(v))
    elif isinstance(obj, list):
        for item in obj:
            found.extend(extract_image_paths_from_obj(item))
    return found


def render_tool_images_html(tool_name, inp_obj, body_str, embedder):
    inp_paths = []
    for p in extract_image_paths_from_obj(inp_obj):
        if p not in inp_paths:
            inp_paths.append(p)

    out_paths = []
    for p in extract_image_paths_from_obj(body_str):
        if p not in inp_paths and p not in out_paths:
            out_paths.append(p)

    is_gen_tool = any(k in (tool_name or "").lower() for k in IMAGE_GEN_TOOLS)
    blocks = []

    for p in inp_paths:
        uri = embedder.to_data_uri(p)
        fname = os.path.basename(p)
        if uri:
            blocks.append(
                f'<details class="asset-ref"><summary>Referenced image: <code>{esc(fname)}</code></summary>'
                f'<img src="{esc(uri)}" alt="{esc(fname)}" loading="lazy" onclick="openLightbox(this.src, this.alt)">'
                f'</details>'
            )

    for p in out_paths:
        uri = embedder.to_data_uri(p)
        fname = os.path.basename(p)
        if not uri:
            continue
        if is_gen_tool:
            blocks.append(
                f'<figure class="media-card">'
                f'<img src="{esc(uri)}" alt="{esc(fname)}" loading="lazy" onclick="openLightbox(this.src, this.alt)">'
                f'<figcaption>{esc(fname)}</figcaption>'
                f'</figure>'
            )
        else:
            blocks.append(
                f'<details class="asset-ref"><summary>Output image: <code>{esc(fname)}</code></summary>'
                f'<img src="{esc(uri)}" alt="{esc(fname)}" loading="lazy" onclick="openLightbox(this.src, this.alt)">'
                f'</details>'
            )

    return "\n".join(blocks)


def _fmt_duration(seconds):
    if seconds is None or seconds < 0:
        return ""
    if seconds < 1:
        return f"{max(1, int(round(seconds * 1000)))}ms"
    if seconds < 10:
        s = f"{seconds:.1f}".rstrip("0").rstrip(".")
        return f"{s}s"
    if seconds < 60:
        return f"{int(round(seconds))}s"
    mins = int(seconds // 60)
    secs = int(round(seconds % 60))
    return f"{mins}m {secs}s" if secs else f"{mins}m"


def _fmt_k(n):
    if not n:
        return "0"
    if n < 1000:
        return str(int(n))
    if n < 100000:
        return f"{n / 1000:.1f}k".replace(".0k", "k")
    return f"{int(round(n / 1000))}k"


def _short_path(p):
    home = os.path.expanduser("~")
    if p.startswith(home + "/"):
        return "~/" + p[len(home) + 1 :]
    parts = [x for x in p.split("/") if x]
    if len(parts) > 3:
        return "…/" + "/".join(parts[-2:])
    return p


def _format_size_stats(embedder):
    if embedder.embedded_count == 0:
        return "0 inline asset(s)"
    raw_mb = embedder.raw_bytes_total / (1024 * 1024)
    emb_mb = embedder.embedded_bytes_total / (1024 * 1024)
    return f"{embedder.embedded_count} asset(s) ({raw_mb:.1f} MB &rarr; {emb_mb:.1f} MB)"


def _parse_iso_epoch(iso_str):
    if not iso_str:
        return None
    try:
        return datetime.datetime.fromisoformat(iso_str.replace("Z", "+00:00")).timestamp()
    except Exception:
        return None
