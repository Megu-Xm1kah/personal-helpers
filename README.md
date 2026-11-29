# personal-helpers

Personal helper scripts and utilities.

## `md-exporter/export-html.py`

Exports an OpenCode or Antigravity chat into one self-contained HTML file: every thinking block, tool call, tool output, and image in a single page that opens offline. Secrets are redacted by default.

Full install and usage notes live in [`md-exporter/README.md`](md-exporter/README.md). Short version:

```bash
python3 md-exporter/export-html.py                    # this chat
python3 md-exporter/export-html.py to download        # /sdcard/Download
python3 md-exporter/export-html.py --sid ses_xxx      # a specific session
python3 md-exporter/export-html.py --no-redact        # keep secrets visible
```

Output defaults to `~/exportedconvos` and can be overridden with `$EXPORTHTML_OUT_DIR` or `~/.config/exporthtml/config.json` (`{"output_dir": "..."}`).

### `/exporthtml` Slash Command Expansion

```text
Run `python3 ~/helpers/md-exporter/export-html.py $ARGUMENTS` and reply with the clickable file link (`[filename.html](/abs/path/to/filename.html)`).
```

## `md-exporter/export-transcript.py`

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
