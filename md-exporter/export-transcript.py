import base64
import datetime
import glob
import hashlib
import json
import os
import re
import shutil
import sqlite3
import sys

ANDROID_SHORTCUTS = {
    "download": "/sdcard/Download",
    "downloads": "/sdcard/Download",
    "documents": "/sdcard/Documents",
    "pictures": "/sdcard/Pictures",
    "dcim": "/sdcard/DCIM",
    "sdcard": "/sdcard",
}

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".avif")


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


def fence(body, lang=""):
    body = body.rstrip("\n")
    ticks = "````"
    while ticks in body:
        ticks += "`"
    return f"{ticks}{lang}\n{body}\n{ticks}"


def slugify(text, max_len=60):
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    if len(s) > max_len:
        s = s[:max_len].rstrip("-")
    return s or "session-transcript"


def default_filename(title=None):
    date_str = datetime.datetime.now().strftime("%Y-%m-%d")
    slug = slugify(title)
    return f"{slug}-{date_str}.md"


def normalize_android_path(p):
    p = p.strip().strip("\"'")
    parts = p.split("/", 1)
    head = parts[0].lower()

    # Map bare Android storage shortcuts: "download" -> "/sdcard/Download", "sdcard/download" -> "/sdcard/Download"
    if head in ANDROID_SHORTCUTS:
        base = ANDROID_SHORTCUTS[head]
        p = f"{base}/{parts[1]}" if len(parts) > 1 and parts[1] else base

    # Canonicalize "/sdcard/download" or "/sdcard/downloads" -> "/sdcard/Download" when "/sdcard/Download" exists
    if re.match(r"^/sdcard/downloads?(?:/|$)", p, re.IGNORECASE) and os.path.isdir("/sdcard/Download"):
        p = re.sub(r"^/sdcard/downloads?", "/sdcard/Download", p, count=1, flags=re.IGNORECASE)

    return os.path.expanduser(p)


def resolve_out_path(raw_out_path, title=None):
    default_dir = os.path.expanduser("~/exportedconvos")
    default_fname = default_filename(title)

    if not raw_out_path:
        stem = os.path.splitext(default_fname)[0]
        return os.path.join(default_dir, stem, default_fname)

    p = normalize_android_path(raw_out_path)
    has_slash = "/" in p or os.sep in p
    ext = os.path.splitext(p)[1].lower()

    # Case 1: Bare filename without directory (e.g. "bro" or "bro.md") -> ~/exportedconvos/bro/bro.md
    if not has_slash and not p.startswith("."):
        fname = p if ext in (".md", ".markdown", ".txt") else f"{p}.md"
        stem = os.path.splitext(fname)[0]
        return os.path.join(default_dir, stem, fname)

    # Case 2: Directory target (e.g. "/sdcard/Download", "~/notes") -> <dir>/<slug>-YYYY-MM-DD/<slug>-YYYY-MM-DD.md
    if p.endswith(("/", os.sep)) or os.path.isdir(p) or ext == "":
        stem = os.path.splitext(default_fname)[0]
        return os.path.join(p.rstrip("/" + os.sep), stem, default_fname)

    # Case 3: Full path with filename (e.g. "/sdcard/Download/bro.md") -> /sdcard/Download/bro/bro.md
    parent_dir = os.path.dirname(p)
    fname = os.path.basename(p)
    stem = os.path.splitext(fname)[0]
    if os.path.basename(parent_dir) == stem:
        return p
    return os.path.join(parent_dir, stem, fname)


def is_dir_token(tok):
    head = tok.strip("\"'").split("/", 1)[0].lower()
    return (
        "/" in tok
        or tok.startswith(("~", "."))
        or head in ANDROID_SHORTCUTS
    )


class AssetCollector:
    """Copies referenced local images and decodes inline image attachments into <bundle_dir>/assets/."""

    def __init__(self, md_out_path):
        self.md_out_path = os.path.abspath(md_out_path)
        self.out_dir = os.path.dirname(self.md_out_path)
        self.assets_dir_name = "assets"
        self.assets_dir_abs = os.path.join(self.out_dir, self.assets_dir_name)
        self._copied_by_src = {}
        self._copied_by_hash = {}
        self._used_names = set()
        self.exported_files = []

    def _unique_dest(self, preferred_name):
        safe_name = os.path.basename(preferred_name) or "image.png"
        stem, ext = os.path.splitext(safe_name)
        if not ext:
            ext = ".png"
        candidate = f"{stem}{ext}"
        counter = 1
        while candidate.lower() in self._used_names:
            candidate = f"{stem}-{counter}{ext}"
            counter += 1
        self._used_names.add(candidate.lower())
        os.makedirs(self.assets_dir_abs, exist_ok=True)
        dest_abs = os.path.join(self.assets_dir_abs, candidate)
        return dest_abs

    @staticmethod
    def _file_md5(path):
        h = hashlib.md5()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()

    def add_local_file(self, src_path):
        if not src_path or src_path.startswith(("http://", "https://", "data:")):
            return None
        expanded = os.path.expanduser(src_path.strip().strip("\"'"))
        if not expanded.lower().endswith(IMAGE_EXTS):
            return None
        if not os.path.isfile(expanded):
            return None

        abs_src = os.path.abspath(expanded)
        if abs_src in self._copied_by_src:
            return self._copied_by_src[abs_src]

        digest = self._file_md5(abs_src)
        if digest in self._copied_by_hash:
            self._copied_by_src[abs_src] = self._copied_by_hash[digest]
            return self._copied_by_hash[digest]

        dest_abs = self._unique_dest(os.path.basename(abs_src))
        if os.path.abspath(dest_abs) != abs_src:
            shutil.copy2(abs_src, dest_abs)
        self._copied_by_src[abs_src] = dest_abs
        self._copied_by_hash[digest] = dest_abs
        self.exported_files.append(dest_abs)
        return dest_abs

    def add_data_uri(self, data_uri, preferred_name=None):
        m = re.match(r"^data:(image/[a-zA-Z0-9.+-]+);base64,(.+)$", data_uri.strip(), re.DOTALL)
        if not m:
            return None
        mime, b64_payload = m.group(1).lower(), m.group(2)
        ext_map = {
            "image/jpeg": ".jpg",
            "image/jpg": ".jpg",
            "image/png": ".png",
            "image/webp": ".webp",
            "image/gif": ".gif",
            "image/bmp": ".bmp",
        }
        ext = ext_map.get(mime, ".png")
        base_name = preferred_name or f"attachment-{len(self.exported_files) + 1}{ext}"
        if not os.path.splitext(base_name)[1]:
            base_name += ext

        try:
            raw_bytes = base64.b64decode(b64_payload)
        except Exception:
            return None

        digest = hashlib.md5(raw_bytes).hexdigest()
        if digest in self._copied_by_hash:
            return self._copied_by_hash[digest]

        dest_abs = self._unique_dest(base_name)
        with open(dest_abs, "wb") as f:
            f.write(raw_bytes)
        self._copied_by_hash[digest] = dest_abs
        self.exported_files.append(dest_abs)
        return dest_abs

    def rewrite_markdown_images(self, text):
        """Rewrites ![caption](/abs/path/img.jpg) outside fenced code blocks to the copied absolute asset path."""
        if not text:
            return text

        lines = text.splitlines(keepends=True)
        out_lines = []
        in_fence = False
        fence_marker = ""

        img_pattern = re.compile(r'!\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)')

        def replace_match(match):
            caption = match.group(1)
            target = match.group(2)
            dest_abs = None
            if target.startswith("data:image/"):
                dest_abs = self.add_data_uri(target)
            else:
                dest_abs = self.add_local_file(target)
            if not dest_abs:
                return match.group(0)
            label = caption or os.path.basename(dest_abs)
            return f"![{label}]({dest_abs})"

        for line in lines:
            stripped = line.lstrip()
            if stripped.startswith(("```", "~~~")):
                marker = stripped[:3]
                if not in_fence:
                    in_fence = True
                    fence_marker = marker
                elif stripped.startswith(fence_marker):
                    in_fence = False
                    fence_marker = ""
                out_lines.append(line)
                continue

            if not in_fence:
                line = img_pattern.sub(replace_match, line)
            out_lines.append(line)

        return "".join(out_lines)


def extract_image_paths_from_obj(obj):
    """Recursively extracts candidate image paths from tool arguments or step metadata."""
    found = []
    if isinstance(obj, str):
        for m in re.findall(r"(?:~|/)[\w./-]+\.(?:png|jpe?g|webp|gif|bmp|avif)", obj, re.IGNORECASE):
            found.append(m)
    elif isinstance(obj, dict):
        for v in obj.values():
            found.extend(extract_image_paths_from_obj(v))
    elif isinstance(obj, list):
        for item in obj:
            found.extend(extract_image_paths_from_obj(item))
    return found


def parse_user_input(raw):
    req_m = re.search(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", raw, re.DOTALL)
    user_body = req_m.group(1) if req_m else raw

    expansions = re.findall(r"<antigem-expansion[^>]*>.*?</antigem-expansion>", user_body, re.DOTALL)
    clean_prompt = re.sub(r"<antigem-expansion[^>]*>.*?</antigem-expansion>", "", user_body, flags=re.DOTALL).strip()

    meta = re.findall(r"<ADDITIONAL_METADATA>.*?</ADDITIONAL_METADATA>", raw, re.DOTALL)
    context_parts = expansions + meta
    return clean_prompt, "\n\n".join(context_parts).strip()


def format_user_turn(out, heading, meta_line, raw, collector=None):
    clean_prompt, harness_ctx = parse_user_input(raw)
    if collector and clean_prompt:
        clean_prompt = collector.rewrite_markdown_images(clean_prompt)
    out.append(heading)
    if meta_line:
        out.append(meta_line)
    out.append("")
    if clean_prompt:
        out.append(clean_prompt)
        out.append("")
    if harness_ctx:
        out.append("<details><summary>Harness Context</summary>")
        out.append("")
        out.append(fence(harness_ctx, "xml"))
        out.append("")
        out.append("</details>")
        out.append("")


def count_steps_per_turn(items, is_user, is_assistant):
    counts = {}
    turn = 0
    for item in items:
        if is_user(item):
            turn += 1
        elif is_assistant(item):
            counts[turn] = counts.get(turn, 0) + 1
    return counts


def export_opencode(sid, out_path=None):
    db_path = os.path.expanduser("~/.local/share/opencode/opencode.db")
    db = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row

    session = db.execute("SELECT title, directory FROM session_v2 WHERE id=?", (sid,)).fetchone()
    title = session["title"] if session and session["title"] else sid
    out_path = resolve_out_path(out_path, title)
    collector = AssetCollector(out_path)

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

    # Mixed-writer sessions: some assistant messages carry content inline in
    # session_message.data["content"] and have no session_part rows at all.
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

    out = []
    out.append(f"# Session transcript — {title}\n")
    out.append(f"- Session ID: `{sid}`")
    out.append(f"- Directory: `{session['directory'] if session else 'n/a'}`")
    out.append(f"- Exported: {ts(datetime.datetime.now().timestamp() * 1000)}")
    out.append("- Source: `~/.local/share/opencode/opencode.db` (`session_message` + `session_part`, seq order)")
    out.append(f"- Messages: {len(msgs)} rows; parts included in full (no truncation)\n")
    out.append("---\n")

    steps_per_turn = count_steps_per_turn(
        msgs, lambda m: m["type"] == "user", lambda m: m["type"] == "assistant"
    )
    user_turn = 0
    step_in_turn = 0
    for m in msgs:
        mtype, seq, t = m["type"], m["seq"], m["time_created"]
        data = json.loads(m["data"])
        when = ts(t)

        if mtype == "user":
            user_turn += 1
            step_in_turn = 0
            format_user_turn(out, f"## User (Turn {user_turn})", when, data.get("text", ""), collector)
            # Catch image file parts attached directly to user messages in OpenCode
            for p in parts_by_msg.get(m["id"], []):
                if p["type"] == "file":
                    pd = p["data"]
                    url = pd.get("url", "")
                    fname = pd.get("filename")
                    rel = collector.add_data_uri(url, fname) if url.startswith("data:") else collector.add_local_file(url)
                    if rel:
                        label = fname or os.path.basename(rel)
                        out.append(f"![{label}]({rel})\n")
        elif mtype == "synthetic":
            out.append(f"<details><summary>System context injected at {when}</summary>\n")
            out.append(fence(data.get("text", "").strip()))
            out.append("</details>\n")
        elif mtype == "system":
            out.append(f"<details><summary>System notice at {when} ({data.get('metadata', {}).get('notice', 'system')})</summary>\n")
            out.append(fence(data.get("text", "").strip()))
            out.append("</details>\n")
        elif mtype in ("agent-switched", "model-switched"):
            detail = data.get("agent") or data.get("model") or json.dumps(
                {k: v for k, v in data.items() if k != "time"}, ensure_ascii=False)
            prev = data.get("previous")
            switched = f"`{prev}` → `{detail}`" if prev else f"→ `{detail}`"
            out.append(f"> {mtype}: {switched} at {when}\n")
        elif mtype == "idle":
            continue
        elif mtype == "assistant":
            step_in_turn += 1
            total_steps = steps_per_turn.get(user_turn, step_in_turn)
            model = data.get("model", {}).get("id", "?")
            agent = data.get("agent", "?")
            out.append(f"## Assistant (Turn {user_turn}, Step {step_in_turn}/{total_steps})")
            out.append(f"{when} · {agent} · {model}\n")
            for p in parts_by_msg.get(m["id"], []):
                pd = p["data"]
                ptype = p["type"]
                if ptype == "reasoning":
                    out.append("<details><summary>Thinking</summary>\n")
                    out.append(pd.get("text", "").strip() + "\n")
                    out.append("</details>\n")
                elif ptype == "tool":
                    state = pd.get("state", {})
                    name = pd.get("name", "?")
                    inp = state.get("input", {})
                    out.append(f"### Tool call — `{name}`\n")
                    if isinstance(inp, dict):
                        out.append("**Input**\n")
                        out.append(fence(json.dumps(inp, indent=2, ensure_ascii=False), "json"))
                    else:
                        out.append(fence(str(inp), "json"))
                    out.append("")
                    texts = [c.get("text", "") for c in state.get("content", []) if c.get("type") == "text"]
                    body = "\n".join(texts).strip()
                    meta = state.get("metadata", {})
                    exit_code = meta.get("exit", "")
                    status = state.get("status", "?")
                    label = f"**Output** ({status}" + (f", exit {exit_code})" if exit_code != "" else ")")
                    if body:
                        out.append(label + "\n")
                        out.append(fence(body))
                    else:
                        out.append(label + " — *(no output)*\n")
                    out.append("")

                    # Copy any local image referenced in tool input/output and link it (skip own exporter logs)
                    linked_rels = []
                    if "export-transcript.py" not in json.dumps(inp, ensure_ascii=False):
                        for candidate in extract_image_paths_from_obj(inp) + extract_image_paths_from_obj(body):
                            rel = collector.add_local_file(candidate)
                            if rel and rel not in linked_rels:
                                linked_rels.append(rel)
                    for rel in linked_rels:
                        out.append(f"- Image asset: [{os.path.basename(rel)}]({rel})")
                    if linked_rels:
                        out.append("")
                elif ptype == "text":
                    rewritten = collector.rewrite_markdown_images(pd.get("text", "").strip())
                    out.append(rewritten + "\n")
                else:
                    out.append(f"<!-- unhandled part type {ptype} (ordinal {p.get('ordinal', '?')}) -->")
                    out.append(fence(json.dumps(pd, indent=2, ensure_ascii=False), "json"))
                    out.append("")
        else:
            out.append(f"<!-- unhandled message type {mtype} seq {seq} -->\n")

    out.append("---\n")
    out.append("*End of transcript.*\n")

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))

    print("wrote", out_path, os.path.getsize(out_path), "bytes")
    if collector.exported_files:
        print(f"copied {len(collector.exported_files)} image asset(s) to {collector.assets_dir_abs}:")
        for asset in collector.exported_files:
            print(" -", asset)


def get_antigravity_title(cid):
    db_path = os.path.expanduser("~/.gemini/antigravity-cli/conversation_summaries.db")
    if not os.path.exists(db_path):
        return None
    try:
        db = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        row = db.execute(
            "SELECT title FROM conversation_summaries WHERE conversation_id=?",
            (cid,),
        ).fetchone()
        return row[0] if row and row[0] else None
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
    collector = AssetCollector(out_path)

    steps = []
    with open(src, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                steps.append(json.loads(line))

    out = [
        f"# Session Transcript — {title}",
        "",
        "- **Host:** Antigravity",
        f"- **Conversation ID:** `{cid}`",
        f"- **Source:** `{src}`",
        "",
        "---",
        "",
    ]

    steps_per_turn = count_steps_per_turn(
        steps, lambda s: s.get("type") == "USER_INPUT", lambda s: s.get("type") == "PLANNER_RESPONSE"
    )
    user_turns = 0
    step_in_turn = 0
    assistant_steps = 0
    thinking_blocks = 0
    tool_calls_count = 0
    tool_outputs_count = 0
    system_notices = 0

    i = 0
    while i < len(steps):
        s = steps[i]
        idx = s.get("step_index")
        stype = s.get("type")
        created_at = format_iso_local(s.get("created_at", ""))
        model = s.get("model", "")

        if stype == "USER_INPUT":
            user_turns += 1
            step_in_turn = 0
            format_user_turn(out, f"## User (Turn {user_turns})", created_at, s.get("content", ""), collector)
            # Catch any attachment paths or inline images stored on USER_INPUT step
            for key in ("images", "attachments", "files"):
                for item in s.get(key) or []:
                    if isinstance(item, str):
                        rel = collector.add_data_uri(item) if item.startswith("data:") else collector.add_local_file(item)
                    elif isinstance(item, dict):
                        val = item.get("url") or item.get("path") or item.get("data") or ""
                        fname = item.get("filename") or item.get("name")
                        rel = collector.add_data_uri(val, fname) if val.startswith("data:") else collector.add_local_file(val)
                    else:
                        rel = None
                    if rel:
                        out.append(f"![{os.path.basename(rel)}]({rel})")
                        out.append("")
            out.append("---")
            out.append("")
            i += 1

        elif stype == "SYSTEM_MESSAGE":
            system_notices += 1
            out.append(f"<details><summary>System Notice (step {idx}, {created_at})</summary>")
            out.append("")
            out.append(fence(s.get("content", "")))
            out.append("")
            out.append("</details>")
            out.append("")
            i += 1

        elif stype == "PLANNER_RESPONSE":
            assistant_steps += 1
            step_in_turn += 1
            total_steps = steps_per_turn.get(user_turns, step_in_turn)
            meta_line = created_at
            if model:
                meta_line += f" · {model}"
            out.append(f"## Assistant (Turn {user_turns}, Step {step_in_turn}/{total_steps})")
            out.append(meta_line)
            out.append("")

            if s.get("thinking"):
                thinking_blocks += 1
                out.append("<details><summary>Thinking</summary>")
                out.append("")
                out.append(s["thinking"].rstrip())
                out.append("")
                out.append("</details>")
                out.append("")

            tcs = s.get("tool_calls") or []
            paired_outputs = []
            j = 1
            while len(paired_outputs) < len(tcs) and i + j < len(steps) and steps[i + j].get("type") == "GENERIC":
                paired_outputs.append(steps[i + j])
                j += 1

            for tc_idx, tc in enumerate(tcs):
                tool_calls_count += 1
                name = tc.get("name", "unknown")
                args = tc.get("arguments", tc.get("args", tc))
                args_str = json.dumps(args, indent=2, ensure_ascii=False) if not isinstance(args, str) else args
                out.append(f"### Tool call — `{name}`")
                out.append("")
                out.append("**Input**")
                out.append("")
                out.append(fence(args_str, "json"))
                out.append("")
                body = ""
                if tc_idx < len(paired_outputs):
                    tool_outputs_count += 1
                    body = paired_outputs[tc_idx].get("content", "").strip()
                    if body:
                        out.append("**Output**")
                        out.append("")
                        out.append(fence(body))
                    else:
                        out.append("**Output** — *(no output)*")
                    out.append("")

                linked_rels = []
                if "export-transcript.py" not in args_str:
                    for candidate in extract_image_paths_from_obj(args) + extract_image_paths_from_obj(body):
                        rel = collector.add_local_file(candidate)
                        if rel and rel not in linked_rels:
                            linked_rels.append(rel)
                for rel in linked_rels:
                    out.append(f"- Image asset: [{os.path.basename(rel)}]({rel})")
                if linked_rels:
                    out.append("")

            if s.get("content"):
                rewritten = collector.rewrite_markdown_images(s["content"].rstrip())
                out.append(rewritten)
                out.append("")

            out.append("---")
            out.append("")
            i += 1 + len(paired_outputs)

        elif stype == "GENERIC":
            tool_outputs_count += 1
            out.append(f"**Output** ({created_at})")
            out.append("")
            out.append(fence(s.get("content", "")))
            out.append("")
            out.append("---")
            out.append("")
            i += 1

        else:
            out.append(f"## Unknown Step ({stype}, step {idx}) — {created_at}")
            out.append("")
            out.append(fence(json.dumps(s, indent=2, ensure_ascii=False), "json"))
            out.append("")
            i += 1

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))

    size = os.path.getsize(out_path)
    print(f"wrote {out_path} {size} bytes")
    if collector.exported_files:
        print(f"copied {len(collector.exported_files)} image asset(s) to {collector.assets_dir_abs}:")
        for asset in collector.exported_files:
            print(" -", asset)
    print(
        f"User turns: {user_turns} | Assistant steps: {assistant_steps} | "
        f"Thinking: {thinking_blocks} | Tool calls: {tool_calls_count} | "
        f"Tool outputs: {tool_outputs_count} | System notices: {system_notices}"
    )


def main():
    args = sys.argv[1:]
    if any(a in ("-h", "--help") for a in args):
        print("Usage: export-transcript.py [--cid <id>] [output_dir_or_file.md]")
        return

    explicit_cid = None
    positional = []

    i = 0
    while i < len(args):
        if args[i] in ("--cid", "-c") and i + 1 < len(args):
            explicit_cid = args[i + 1]
            i += 2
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
            # Combined phrasing: "/export to download as bro" -> "/sdcard/Download/bro.md"
            ext = os.path.splitext(custom_name)[1].lower()
            fname = custom_name if ext in (".md", ".markdown", ".txt") else f"{custom_name}.md"
            out_path = os.path.join(normalize_android_path(dir_toks[-1]), fname)
        elif dir_toks:
            # Directory phrasing: "/export to download" or "/export to sdcard/download"
            out_path = dir_toks[-1]
        elif custom_name:
            # Filename phrasing: "/export as bro" or "/export as bro.md"
            out_path = custom_name
        else:
            md_toks = [tok for tok in positional if tok.lower().endswith((".md", ".markdown", ".txt"))]
            if md_toks:
                out_path = md_toks[-1]

    sid = os.environ.get("OPENCODE_SESSION_ID", "")
    if explicit_cid:
        export_antigravity(explicit_cid, out_path)
    elif sid and sid != "__SESSION_ID__":
        export_opencode(sid, out_path)
    else:
        export_antigravity(os.environ.get("ANTIGRAVITY_CONVERSATION_ID"), out_path)


if __name__ == "__main__":
    main()
