"""Base stylesheet: theme tokens, layout, nav, bubbles, trace rows, thinking body."""


CSS_BASE = """  :root {
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    --bg: #000000;
    --surface: #0b0c10;
    --surface-2: #14161d;
    --border: #222530;
    --text: #eef0f6;
    --muted: #8b91a5;
    --accent: #fb923c;
    --accent-soft: rgba(249, 115, 22, 0.16);
    --link: #38bdf8;
    --user-bg: #16181f;
    --code-bg: #07080b;
    --bar-bg: rgba(0, 0, 0, 0.86);
    --in-accent: #60a5fa;
    --in-soft: rgba(96, 165, 250, 0.14);
    --out-accent: #22c55e;
    --out-soft: rgba(34, 197, 94, 0.14);
    --err-accent: #ef4444;
    --err-soft: rgba(239, 68, 68, 0.15);
    --tok-kw: #c084fc;
    --tok-str: #86efac;
    --tok-num: #fdba74;
    --tok-cmt: #6b7280;
    --tok-fn: #60a5fa;
    --tok-var: #7dd3fc;
    --tok-tag: #f472b6;
    --tok-attr: #fed7aa;
    --tok-op: #94a3b8;
    --tok-redact-bg: rgba(249, 115, 22, 0.18);
    --tok-redact-fg: #fb923c;
  }
  * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
  html { font-size: 16.5px; }
  body {
    margin: 0;
    padding: 0;
    background: var(--bg);
    color: var(--text);
    font-family: var(--sans);
    font-size: 1rem;
    line-height: 1.6;
    overflow-x: clip;
    overflow-wrap: break-word;
  }
  body.lb-open {
    overflow: hidden;
  }
  #top-bar {
    position: sticky;
    top: 0;
    z-index: 1000;
    background: var(--bar-bg);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border-bottom: 1px solid var(--border);
    padding: 8px 14px;
  }
  .top-bar-inner {
    max-width: 820px;
    margin: 0 auto;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .bar-left {
    display: flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
  }
  .bar-btn {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 5px 11px;
    border-radius: 999px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--text);
    font-family: inherit;
    font-size: 0.8rem;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
    transition: border-color 0.15s ease, color 0.15s ease, transform 0.1s ease, background-color 0.15s ease;
  }
  .bar-btn:hover { border-color: var(--accent); }
  .bar-btn:active { transform: scale(0.96); }
  .turn-counter {
    display: inline-flex;
    align-items: center;
    gap: 2px;
    padding: 5px 11px;
    border-radius: 999px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--muted);
    font-family: var(--mono);
    font-size: 0.78rem;
    font-weight: 600;
    line-height: 1.25;
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
    cursor: pointer;
    transition: border-color 0.15s ease, transform 0.1s ease;
  }
  .turn-counter:hover,
  #turn-counter[aria-expanded="true"] { border-color: var(--accent); }
  .turn-counter:active { transform: scale(0.96); }
  .turn-counter #tc-cur {
    color: var(--accent);
    font-weight: 700;
  }
  .turn-counter .tc-sep {
    margin: 0 2px;
    opacity: 0.6;
  }
  .turn-counter .tc-caret {
    margin-left: 4px;
    font-size: 0.72em;
    opacity: 0.78;
    transition: transform 0.16s ease;
  }
  #turn-counter[aria-expanded="true"] .tc-caret {
    transform: rotate(180deg);
    color: var(--accent);
    opacity: 1;
  }
  .jump-wrap {
    position: relative;
    margin-left: auto;
  }
  .jump-menu {
    position: absolute;
    top: calc(100% + 7px);
    right: 0;
    width: min(295px, 84vw);
    max-height: min(295px, 46vh);
    overflow-y: auto;
    overscroll-behavior: contain;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 15px;
    padding: 6px;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.55);
    opacity: 0;
    transform: translateY(-6px) scale(0.97);
    transform-origin: top right;
    pointer-events: none;
    transition: opacity 0.16s ease, transform 0.16s cubic-bezier(0.2, 0.9, 0.3, 1);
    z-index: 1050;
  }
  .jump-menu.open {
    opacity: 1;
    transform: translateY(0) scale(1);
    pointer-events: auto;
  }
  .jump-item {
    width: 100%;
    display: flex;
    align-items: center;
    gap: 9px;
    padding: 7px 9px;
    border: none;
    border-radius: 10px;
    background: transparent;
    color: var(--text);
    font-family: inherit;
    font-size: 0.88rem;
    text-align: left;
    cursor: pointer;
    transition: background-color 0.12s ease, color 0.12s ease;
  }
  .jump-item:hover {
    background: var(--surface-2);
  }
  .jump-item.active {
    background: var(--accent-soft);
    color: var(--accent);
  }
  .jump-num {
    flex-shrink: 0;
    min-width: 24px;
    text-align: center;
    padding: 2px 6px;
    border-radius: 6px;
    background: var(--surface-2);
    color: var(--muted);
    font-family: var(--mono);
    font-size: 0.79rem;
    font-weight: 700;
  }
  .jump-item.active .jump-num {
    background: var(--accent);
    color: var(--bg);
  }
  .jump-txt {
    flex: 1;
    min-width: 0;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  #simple-toggle .dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--muted);
    transition: background 0.15s ease, box-shadow 0.15s ease;
  }
  body.simple-mode #simple-toggle {
    border-color: var(--accent);
    color: var(--accent);
  }
  body.simple-mode #simple-toggle .dot {
    background: var(--accent);
    box-shadow: 0 0 8px var(--accent);
  }
  body.simple-mode .work-group,
  body.simple-mode .trace-row,
  body.simple-mode .meta-details,
  body.simple-mode .switch-divider,
  body.simple-mode .user-row.meta-only,
  body.simple-mode .assistant-turn.meta-only,
  body.simple-mode #work-toggle {
    display: none !important;
  }
  @keyframes panelReveal {
    from { opacity: 0; transform: translateY(-4px); }
    to { opacity: 1; transform: translateY(0); }
  }
  details[open] > .work-body,
  details[open] > .trace-body,
  details[open] > .meta-list,
  details[open] > pre,
  details[open] > .code-wrap {
    animation: panelReveal 0.18s cubic-bezier(0.22, 1, 0.36, 1);
  }
  @supports (interpolate-size: allow-keywords) {
    :root { interpolate-size: allow-keywords; }
    details::details-content {
      transition: block-size 0.22s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.18s ease, content-visibility 0.22s allow-discrete;
      block-size: 0;
      opacity: 0;
      overflow: hidden;
    }
    details[open]::details-content {
      block-size: auto;
      opacity: 1;
    }
  }
  .container {
    max-width: 820px;
    margin: 0 auto;
    padding: 14px 14px 56px 14px;
  }
  header.doc-header {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 16px 18px;
    margin-bottom: 18px;
  }
  header.doc-header h1 {
    margin: 0 0 10px 0;
    font-size: 1.28rem;
    line-height: 1.3;
  }
  .meta-list {
    margin: 0;
    padding-left: 18px;
    color: var(--muted);
    font-size: 0.84rem;
  }
  .meta-list code {
    color: var(--text);
    background: var(--surface-2);
    padding: 1px 5px;
    border-radius: 5px;
    overflow-wrap: anywhere;
  }
  /* Chat-first User Bubble */
  .user-row {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    margin: 18px 0 10px 0;
    scroll-margin-top: 64px;
  }
  .user-bubble {
    max-width: min(86%, 680px);
    background: var(--user-bg);
    border: 1px solid var(--border);
    border-radius: 18px 18px 5px 18px;
    padding: 10px 15px;
    color: var(--text);
  }
  .user-bubble p:first-child { margin-top: 0; }
  .user-bubble p:last-child { margin-bottom: 0; }
  .user-time {
    font-size: 0.72rem;
    color: var(--muted);
    opacity: 0.78;
    margin: 3px 4px 0 0;
    font-family: var(--mono);
  }
  .user-cmd {
    font-family: inherit;
    font-size: inherit;
    font-weight: inherit;
    line-height: inherit;
  }
  .cmd-name {
    color: var(--accent);
    font-weight: 600;
  }
  .turn-stamp {
    font-size: 0.78rem;
    color: var(--muted);
    align-self: flex-start;
  }
  .user-media {
    margin-top: 8px;
    max-width: min(86%, 680px);
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 8px;
  }
  .user-media .media-card {
    margin: 0;
    max-width: 100%;
  }
  .user-media .media-card img {
    max-height: 360px;
  }
  .attach-list {
    display: flex;
    flex-wrap: wrap;
    justify-content: flex-end;
    gap: 6px;
    max-width: 100%;
  }
  .attach-chip {
    display: inline-flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
    padding: 5px 10px;
    border-radius: 10px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--text);
    font-size: 0.78rem;
    max-width: 100%;
  }
  .attach-ico {
    display: inline-flex;
    align-items: center;
    color: var(--accent);
    flex-shrink: 0;
  }
  .attach-name {
    font-family: var(--mono);
    font-weight: 600;
    overflow-wrap: anywhere;
  }
  .attach-meta {
    color: var(--muted);
    font-family: var(--mono);
    font-size: 0.72rem;
    white-space: nowrap;
  }
  .img-pill {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 6px 12px;
    border-radius: 999px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--text);
    font-family: inherit;
    font-size: 0.8rem;
    font-weight: 600;
    cursor: pointer;
    max-width: 100%;
    transition: border-color 0.15s ease, background-color 0.15s ease, transform 0.12s ease;
  }
  .img-pill:hover {
    border-color: var(--accent);
    background: var(--surface-2);
  }
  .img-pill:active {
    transform: scale(0.97);
  }
  .pill-ico {
    display: inline-flex;
    align-items: center;
    color: var(--accent);
    flex-shrink: 0;
  }
  .pill-data {
    display: none;
  }
  .pill-label {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .pill-chev {
    display: inline-flex;
    color: var(--muted);
    flex-shrink: 0;
  }
  .user-meta {
    align-self: stretch;
    margin-top: 6px;
  }
  .local-link {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
    vertical-align: middle;
  }
  .path-copy {
    padding: 1px 7px;
    border-radius: 999px;
    border: 1px solid var(--border);
    background: var(--surface-2);
    color: var(--link);
    font-family: inherit;
    font-size: 0.74rem;
    font-weight: 600;
    cursor: pointer;
  }
  .path-copy:hover { border-color: var(--link); }
  /* Assistant flow directly on canvas */
  .assistant-turn {
    margin: 6px 0 18px 0;
  }
  .assistant-prose {
    margin: 10px 0;
  }
  .assistant-prose > p:first-child { margin-top: 0; }
  .assistant-prose > p:last-child { margin-bottom: 0; }
  .assistant-prose h1, .thinking-body h1 { font-size: 1.22em; line-height: 1.3; margin: 0.9em 0 0.45em; }
  .assistant-prose h2, .thinking-body h2 { font-size: 1.13em; line-height: 1.35; margin: 0.85em 0 0.4em; }
  .assistant-prose h3, .thinking-body h3 { font-size: 1.05em; line-height: 1.4; margin: 0.75em 0 0.35em; }
  .assistant-prose h4, .assistant-prose h5, .assistant-prose h6,
  .thinking-body h4, .thinking-body h5, .thinking-body h6 { font-size: 1em; margin: 0.65em 0 0.3em; }
  a { color: var(--link); text-decoration: underline; text-underline-offset: 2px; overflow-wrap: anywhere; }
  code {
    font-family: var(--mono);
    font-size: 0.88em;
    background: var(--accent-soft);
    color: var(--accent);
    padding: 1px 6px;
    border-radius: 5px;
    max-width: 100%;
    overflow-wrap: anywhere;
    word-break: break-word;
  }
  /* Model switch divider */
  .switch-divider {
    display: flex;
    align-items: center;
    gap: 10px;
    margin: 18px 0;
    color: var(--muted);
    font-size: 0.78rem;
    text-align: center;
  }
  .switch-divider::before,
  .switch-divider::after {
    content: "";
    flex: 1;
    border-top: 1px dashed var(--border);
  }
  /* Worked Summary Group */
  details.work-group {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 13px;
    margin: 8px 0 12px 0;
    padding: 0;
    overflow: hidden;
  }
  details.work-group.has-err {
    border-color: rgba(239, 68, 68, 0.42);
  }
  summary.work-summary {
    list-style: none;
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 13px;
    cursor: pointer;
    user-select: none;
    transition: background-color 0.14s ease;
  }
  summary.work-summary:hover { background: rgba(255, 255, 255, 0.03); }
  summary.work-summary::-webkit-details-marker { display: none; }
  .work-icon {
    flex-shrink: 0;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }
  .work-icon.ok { color: var(--out-accent); }
  .work-icon.err { color: var(--err-accent); }
  .work-meta {
    flex: 1;
    min-width: 0;
  }
  .work-title {
    font-size: 0.88rem;
    font-weight: 700;
    color: var(--text);
    line-height: 1.3;
  }
  .work-fail {
    color: var(--err-accent);
  }
  .work-preview {
    font-size: 0.78rem;
    color: var(--muted);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    margin-top: 2px;
    font-family: var(--mono);
  }
  .work-chev, .trace-chev {
    flex-shrink: 0;
    display: inline-flex;
    color: var(--muted);
    transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1);
  }
  details.work-group[open] > summary.work-summary .work-chev,
  details.trace-row[open] > summary.trace-summary .trace-chev {
    transform: rotate(90deg);
  }
  details.work-group[open] > summary.work-summary .work-preview,
  details.trace-row[open] > summary.trace-summary .trace-preview {
    display: none;
  }
  .work-body {
    border-top: 1px solid var(--border);
    padding: 6px 10px 10px 10px;
    background: var(--bg);
  }
  /* Sleek Single-line Trace Rows */
  details.trace-row {
    background: transparent;
    border: none;
    border-radius: 8px;
    margin: 2px 0;
    padding: 0;
  }
  summary.trace-summary {
    list-style: none;
    display: flex;
    align-items: center;
    gap: 7px;
    padding: 5px 6px;
    border-radius: 8px;
    cursor: pointer;
    user-select: none;
    font-size: 0.86rem;
    color: var(--text);
    transition: background-color 0.14s ease;
  }
  summary.trace-summary:hover { background: rgba(255, 255, 255, 0.04); }
  summary.trace-summary::-webkit-details-marker { display: none; }
  .trace-ico {
    flex-shrink: 0;
    display: inline-flex;
    align-items: center;
  }
  .trace-ico.brain { color: var(--accent); }
  .trace-ico.term, .trace-ico.file, .trace-ico.edit { color: var(--out-accent); }
  .trace-ico.image { color: #f472b6; }
  .trace-ico.tool { color: var(--in-accent); }
  .trace-ico.err { color: var(--err-accent); }
  .trace-label {
    font-weight: 700;
    flex-shrink: 0;
  }
  .trace-preview {
    flex: 1;
    min-width: 0;
    color: var(--muted);
    font-size: 0.8rem;
    font-family: var(--mono);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .trace-status {
    font-size: 0.76rem;
    color: var(--muted);
    flex-shrink: 0;
    margin-left: auto;
  }
  .exit-badge {
    flex-shrink: 0;
    margin-left: auto;
    font-family: var(--mono);
    font-size: 0.74rem;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 6px;
  }
  .exit-badge.ok {
    background: var(--out-soft);
    color: var(--out-accent);
  }
  .exit-badge.err {
    background: var(--err-soft);
    color: var(--err-accent);
  }
  .trace-body {
    padding: 4px 0 8px 20px;
  }
  .thinking-body {
    color: var(--muted);
    font-family: var(--mono);
    font-size: 0.9rem;
    line-height: 1.55;
  }
  .thinking-body p:first-child { margin-top: 0; }
  .thinking-body p:last-child { margin-bottom: 0; }"""
