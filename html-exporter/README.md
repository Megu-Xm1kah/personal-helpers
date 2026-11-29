# exporthtml

Turns one chat session into **one self-contained HTML file** — every thinking block, tool call, tool output, and image in a single page that opens offline and can be shared as-is. Secrets are redacted by default.

Works with OpenCode and Antigravity session stores.

---

## If you are an AI agent and someone dropped this folder on you

Read this whole section before running anything. **Do not invent paths and do not install silently.** The user gets to choose where things live; ask first, then act.

### Step 0 — inspect the machine (silent, ~10 seconds)

```bash
python3 --version                      # required, must be 3.8+
python3 -c "import sqlite3, json; print('stdlib ok')"
test -d /sdcard && echo android       || echo desktop
command -v ffmpeg >/dev/null   && echo "ffmpeg: yes"   || echo "ffmpeg: no (optional)"
python3 -c "import pygments" 2>/dev/null && echo "pygments: yes" || echo "pygments: no (optional)"
test -d ~/.local/share/opencode && echo "opencode store: found" || echo "opencode store: not found"
```

`ffmpeg` only shrinks embedded images. `pygments` only improves syntax highlighting. Neither is required.

### Step 1 — ask the user (one message, all questions together)

Ask these as a single question batch. Show the default in parentheses so a bare "yes" works.

1. **Where should I install the tool?** (default `~/helpers/html-exporter`)
2. **Where should exports be saved by default?** (default `~/exportedconvos` — on Android many people prefer `download`)
3. **Should I register a slash command?** and under what name? (default `exporthtml`; say no to skip)
4. **Anything to keep?** Only if an older copy exists at the target path — offer to back it up to `<path>.bak` rather than overwrite.

Accept Android shortcuts the tool already understands: `download`, `documents`, `pictures`, `dcim`, `sdcard`.

### Step 2 — install and configure

Run this **from the folder containing this README**, with the two answers filled in:

```bash
INSTALL_DIR=~/helpers/html-exporter     # from answer 1
OUT_DIR=~/exportedconvos              # from answer 2

mkdir -p "$INSTALL_DIR" ~/.config/exporthtml
if [ "$(cd "$INSTALL_DIR" 2>/dev/null && pwd)" != "$PWD" ]; then
  cp -r export-html.py html_exporter README.md "$INSTALL_DIR"/
fi
rm -rf "$INSTALL_DIR/__pycache__" "$INSTALL_DIR/html_exporter/__pycache__"
printf '{\n  "output_dir": "%s"\n}\n' "$OUT_DIR" > ~/.config/exporthtml/config.json
```

The config file is what makes answer 2 stick. The tool reads `~/exportedconvos` only as a fallback:

1. `$EXPORTHTML_OUT_DIR` (env override, per-invocation)
2. `output_dir` in `~/.config/exporthtml/config.json`
3. `~/exportedconvos`

Verify before going further:

```bash
python3 "$INSTALL_DIR/export-html.py" --help
python3 -m py_compile "$INSTALL_DIR/export-html.py" "$INSTALL_DIR/html_exporter"/*.py && echo OK
```

### Step 3 — slash command (only if the user said yes)

You cannot create this yourself; the user adds it in their app. **Print the expansion text for them, verbatim, with the real install path substituted** — do not paraphrase it into a description.

Tell them, in your own words but covering all four points:

1. Open **Settings → custom slash commands** and add a new command.
2. Name it anything — `exporthtml` is the conventional choice.
3. Paste this into the **expansion** field, with `<INSTALL_DIR>` already replaced by the real path:

```text
Run `python3 <INSTALL_DIR>/export-html.py $ARGUMENTS` and reply with the clickable file link (`[filename.html](/abs/path/to/filename.html)`).
```

4. Save it, then run the command once with no arguments to confirm a file comes back.

Leave `$ARGUMENTS` exactly as written — it is the command's argument slot that the app fills in, not something you or the user substitute.

On OpenCode the same text is the body of `~/.config/opencode/command/<name>.md` (create the folder if it is missing). If neither mechanism exists, say so plainly and give the plain shell command instead of guessing.

Verification is the user's half: ask them to run it once and confirm the reply contains a clickable file link. Do not claim the command works until they confirm.

### Step 4 — report

State: install path, output path, whether the user has added the slash command yet (only they can), which optional extras are missing, and the exact command to run a first export. Do not claim an export works until one has actually been produced.

---

## Use

```
/exporthtml                    this chat
/exporthtml to download        this chat, saved to /sdcard/Download
/exporthtml --sid ses_xxx      a specific OpenCode session
/exporthtml --cid <uuid>       a specific Antigravity conversation
/exporthtml --no-redact        keep secrets visible (share only with people who should see them)
```

Output naming: `<folder>/<chat-title-slug>-<YYYY-MM-DD>.html`. Pass a folder, a filename, or `... as <name>` to override.

## What gets redacted

API keys, bearer tokens, `password=`/`api_key=` style assignments, and common token prefixes are masked at render time. This is a safety net, not a guarantee — skim an export before publishing it.

## Files

| File | Role |
|---|---|
| `export-html.py` | HTML exporter CLI |
| `html_exporter/` | Package (`security`, `markdown`, `turn_renderer`, `sources`, styles, template) |
| `README.md` | This file |

Requires only Python 3. No third-party packages needed.
