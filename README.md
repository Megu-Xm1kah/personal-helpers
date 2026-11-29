# personal-helpers

Personal helper scripts and utilities.

## `html-exporter/`

Turns an OpenCode or Antigravity chat into one self-contained HTML file: every thinking block, tool call, tool output, and image in a single page that opens offline. Secrets are redacted by default.

Install and usage notes, including the agent-driven setup flow, live in [`html-exporter/README.md`](html-exporter/README.md). Short version:

```bash
python3 html-exporter/export-html.py                  # this chat
python3 html-exporter/export-html.py to download      # /sdcard/Download
python3 html-exporter/export-html.py --sid ses_xxx    # a specific session
python3 html-exporter/export-html.py --no-redact      # keep secrets visible
```

Output defaults to `~/exportedconvos` and can be overridden with `$EXPORTHTML_OUT_DIR` or `~/.config/exporthtml/config.json` (`{"output_dir": "..."}`).

### `/exporthtml` Slash Command Expansion

```text
Run `python3 ~/helpers/html-exporter/export-html.py $ARGUMENTS` and reply with the clickable file link (`[filename.html](/abs/path/to/filename.html)`).
```

## `md-exporter/`

Exports AntiGem conversation transcripts to Markdown.

### `/export` Slash Command Expansion

```text
Run `python3 ~/helpers/md-exporter/export-transcript.py` and reply with the clickable file link (`[filename.md](/abs/path/to/filename.md)`).
```

### Usage Shortcuts

```bash
# Export the latest conversation transcript
python3 ~/helpers/md-exporter/export-transcript.py

# Or run from this repo
python3 md-exporter/export-transcript.py
```

## Requirements

Python 3 only. `ffmpeg` and `pygments` are optional and only affect image size and syntax highlighting.
