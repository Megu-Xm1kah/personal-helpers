"""Component stylesheet: cards, stats, code blocks, tokens, tables, lightbox, media queries."""


CSS_COMPONENTS = """  /* Terminal & File Expanded Cards */
  .term-card, .file-card {
    background: var(--code-bg);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 8px 10px;
    margin: 4px 0;
  }
  .term-card.err {
    border-color: rgba(239, 68, 68, 0.4);
  }
  .term-card .code-wrap, .file-card .code-wrap {
    margin: 4px 0;
  }
  .term-cmd pre {
    border: none;
    background: transparent;
    padding: 4px 48px 4px 2px;
    margin: 0;
    color: var(--accent);
    font-weight: 600;
  }
  .term-out pre {
    border: none;
    border-top: 1px solid var(--border);
    border-radius: 0;
    background: transparent;
    padding: 8px 4px 2px 2px;
    margin: 2px 0 0 0;
    max-height: 400px;
    overflow-y: auto;
  }
  .file-card-head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
    padding-bottom: 6px;
    margin-bottom: 6px;
    border-bottom: 1px solid var(--border);
    font-family: var(--mono);
    font-size: 0.8rem;
  }
  .file-title {
    color: var(--accent);
    font-weight: 700;
  }
  .file-path {
    color: var(--muted);
    font-size: 0.76rem;
  }
  .file-out pre {
    border: none;
    background: transparent;
    padding: 6px 2px 2px 2px;
    margin: 0;
    max-height: 420px;
    overflow-y: auto;
  }
  /* Token & Model Stats Footer Pill (smart 1-line or 2-line rounding) */
  .stats-pill {
    display: inline-flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 4px 10px;
    margin-top: 10px;
    padding: 5px 12px;
    border-radius: 13px;
    border: 1px solid var(--border);
    background: var(--surface);
    font-family: var(--mono);
    font-size: 0.76rem;
    line-height: 1.45;
    color: var(--muted);
    max-width: 100%;
  }
  .stat-item.in { color: var(--in-accent); }
  .stat-item.out { color: var(--out-accent); }
  .stat-item.ctx { color: var(--accent); }
  .stat-item.dur { color: var(--text); }
  .stat-time { color: var(--muted); opacity: 0.85; }
  .stat-model { color: var(--muted); }
  .term-empty {
    font-size: 0.8rem;
    color: var(--muted);
    font-style: italic;
    padding: 6px 2px 2px 2px;
    border-top: 1px solid var(--border);
    margin-top: 4px;
  }
  /* Code Blocks & Copy */
  .code-wrap {
    position: relative;
    margin: 8px 0;
  }
  .code-lang {
    position: absolute;
    top: 7px;
    right: 58px;
    font-size: 0.72rem;
    color: var(--muted);
    text-transform: uppercase;
    pointer-events: none;
  }
  .copy-btn {
    position: absolute;
    top: 4px;
    right: 5px;
    z-index: 2;
    padding: 2px 7px;
    border-radius: 6px;
    border: 1px solid var(--border);
    background: var(--surface-2);
    color: var(--muted);
    font-family: inherit;
    font-size: 0.72rem;
    font-weight: 600;
    cursor: pointer;
    opacity: 0.82;
    transition: opacity 0.15s ease, color 0.15s ease, border-color 0.15s ease;
  }
  .copy-btn:hover { opacity: 1; color: var(--text); border-color: var(--accent); }
  pre {
    margin: 6px 0;
    padding: 10px 11px;
    background: var(--code-bg);
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow-x: auto;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    font-family: var(--mono);
    font-size: 0.84rem;
    line-height: 1.45;
  }
  .code-wrap > pre {
    padding-top: 26px;
  }
  .term-card .code-wrap > pre,
  .file-card .file-out > pre {
    padding-top: 8px;
    padding-right: 52px;
  }
  pre code {
    background: none;
    color: var(--text);
    padding: 0;
    font-size: inherit;
  }
  details.meta-details, details.asset-ref {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 7px 10px;
    margin: 8px 0;
  }
  details.meta-details > summary, details.asset-ref > summary {
    cursor: pointer;
    font-weight: 600;
    font-size: 0.84rem;
    color: var(--muted);
    user-select: none;
  }
  .tool-io {
    background: transparent;
    border: none;
    border-top: 1px solid var(--border);
    border-left: 3px solid transparent;
    border-radius: 0;
    padding: 6px 0 2px 8px;
    margin: 5px 0 0 0;
  }
  .tool-io > summary {
    cursor: pointer;
    font-weight: 600;
    font-size: 0.84rem;
    color: var(--muted);
    user-select: none;
  }
  .tool-io.tool-in { border-left-color: var(--in-accent); }
  .tool-io.tool-out { border-left-color: var(--out-accent); }
  .tool-io.tool-err { border-left-color: var(--err-accent); }
  .io-pill {
    display: inline-block;
    font-size: 0.72rem;
    font-weight: 700;
    padding: 1px 8px;
    border-radius: 999px;
  }
  .io-pill.in { background: var(--in-soft); color: var(--in-accent); }
  .io-pill.out { background: var(--out-soft); color: var(--out-accent); }
  .io-pill.err { background: var(--err-soft); color: var(--err-accent); }
  .io-meta { font-size: 0.76rem; color: var(--muted); font-weight: 500; }
  .tool-io pre { max-height: 420px; overflow-y: auto; }
  .code-field.diff-old pre { border-color: rgba(239, 68, 68, 0.42); background: rgba(239, 68, 68, 0.06); }
  .code-field.diff-old .field-label { color: var(--err-accent); }
  .code-field.diff-new pre { border-color: rgba(34, 197, 94, 0.42); background: rgba(34, 197, 94, 0.06); }
  .code-field.diff-new .field-label { color: var(--out-accent); }
  /* Syntax & semantic token colors */
  pre code .k, pre code .kc, pre code .kd, pre code .kn, pre code .kp, pre code .kr, pre code .kt, pre code .ow { color: var(--tok-kw); font-weight: 600; }
  pre code .s, pre code .sa, pre code .sb, pre code .sc, pre code .dl, pre code .sd, pre code .s2, pre code .se, pre code .sh, pre code .si, pre code .sx, pre code .sr, pre code .s1, pre code .ss { color: var(--tok-str); }
  pre code .c, pre code .ch, pre code .cm, pre code .cp, pre code .cpf, pre code .c1, pre code .cs { color: var(--tok-cmt); font-style: italic; }
  pre code .m, pre code .mb, pre code .mf, pre code .mh, pre code .mi, pre code .il, pre code .mo { color: var(--tok-num); }
  pre code .nf, pre code .fm, pre code .nc, pre code .nd, pre code .ne { color: var(--tok-fn); }
  pre code .nb, pre code .bp, pre code .nv, pre code .vc, pre code .vg, pre code .vi, pre code .vm, pre code .nx { color: var(--tok-var); }
  pre code .nt { color: var(--tok-tag); }
  pre code .na, pre code .ni { color: var(--tok-attr); }
  pre code .o, pre code .p { color: var(--tok-op); }
  pre code .err, pre code .gd { color: var(--err-accent); }
  pre code .gi { color: var(--out-accent); }
  pre code .code-lines {
    display: block;
    white-space: normal;
  }
  pre code .code-line {
    display: grid;
    grid-template-columns: var(--ln-w, 3ch) minmax(0, 1fr);
    column-gap: 1ch;
    align-items: baseline;
  }
  pre code .code-line.code-plain {
    display: block;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  pre code .code-line.code-plain:empty::after {
    content: " ";
    white-space: pre;
  }
  pre code .tok-ln {
    text-align: right;
    white-space: pre;
    user-select: none;
    -webkit-user-select: none;
  }
  pre code .tok-ln::before {
    content: attr(data-ln);
    color: var(--muted);
    opacity: 0.68;
    user-select: none;
    -webkit-user-select: none;
  }
  pre code .code-txt {
    display: block;
    min-width: 0;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  pre code .tok-url { color: var(--link); text-decoration: underline; }
  pre code .tok-path { color: var(--tok-var); }
  pre code .tok-err { color: var(--err-accent); font-weight: 700; }
  pre code .tok-ok { color: var(--out-accent); font-weight: 700; }
  pre code .tok-flag { color: var(--tok-kw); }
  pre code .tok-num { color: var(--tok-num); }
  pre code .tok-redact {
    background: var(--tok-redact-bg);
    color: var(--tok-redact-fg);
    border-radius: 4px;
    padding: 0 4px;
    font-weight: 700;
  }
  .kv-row {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin: 4px 0 6px 0;
  }
  .kv-chip {
    font-size: 0.76rem;
    color: var(--muted);
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 2px 6px;
  }
  .field-label {
    font-size: 0.73rem;
    color: var(--muted);
    font-weight: 600;
    margin-top: 4px;
  }
  .tool-empty {
    font-size: 0.8rem;
    color: var(--muted);
    padding: 4px 0;
    border-top: 1px solid var(--border);
    margin-top: 4px;
  }
  .media-card {
    margin: 12px 0;
    padding: 8px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    text-align: center;
  }
  .media-card img, .asset-ref img {
    max-width: 100%;
    max-height: 540px;
    border-radius: 8px;
    cursor: zoom-in;
    display: block;
    margin: 0 auto;
  }
  .media-card figcaption {
    margin-top: 6px;
    font-size: 0.76rem;
    color: var(--muted);
    word-break: break-all;
  }
  blockquote {
    margin: 10px 0;
    padding: 6px 12px;
    border-left: 3px solid var(--accent);
    background: var(--surface);
    border-radius: 0 8px 8px 0;
  }
  .table-wrap {
    overflow-x: auto;
    margin: 10px 0;
    border: 1px solid var(--border);
    border-radius: 10px;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.86rem;
  }
  th, td {
    border-bottom: 1px solid var(--border);
    border-right: 1px solid var(--border);
    padding: 8px 10px;
    text-align: left;
  }
  th:last-child, td:last-child { border-right: none; }
  tr:last-child td { border-bottom: none; }
  th { background: var(--surface); font-weight: 700; }
  footer.doc-footer {
    text-align: center;
    color: var(--muted);
    font-size: 0.78rem;
    margin: 26px 0 10px 0;
  }
  #scroll-fab {
    position: fixed;
    bottom: 14px;
    right: 14px;
    z-index: 950;
    display: inline-flex;
    border-radius: 999px;
    border: 1px solid var(--border);
    background: var(--bar-bg);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    overflow: hidden;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.35);
  }
  #scroll-fab button {
    background: transparent;
    border: none;
    color: var(--accent);
    padding: 7px 11px;
    font-size: 0.9rem;
    font-weight: 700;
    cursor: pointer;
    line-height: 1;
    transition: background-color 0.14s ease;
  }
  #scroll-fab button:hover { background: var(--surface-2); }
  #scroll-fab button + button {
    border-left: 1px solid var(--border);
  }
  #lightbox {
    display: flex;
    visibility: hidden;
    opacity: 0;
    pointer-events: none;
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, 0.9);
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    z-index: 9999;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    transition: opacity 0.2s ease, visibility 0.2s ease;
  }
  #lightbox.active {
    visibility: visible;
    opacity: 1;
    pointer-events: auto;
  }
  #lb-top {
    position: absolute;
    top: 12px;
    left: 14px;
    right: 14px;
    z-index: 3;
    display: flex;
    align-items: center;
    justify-content: space-between;
    pointer-events: none;
  }
  #lb-counter {
    pointer-events: auto;
    padding: 4px 12px;
    border-radius: 999px;
    border: 1px solid rgba(255, 255, 255, 0.16);
    background: rgba(18, 20, 26, 0.82);
    color: var(--muted);
    font-family: var(--mono);
    font-size: 0.8rem;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
  }
  #lb-counter #lb-cur {
    color: var(--accent);
    font-weight: 700;
  }
  #lightbox-close {
    pointer-events: auto;
    width: 38px;
    height: 38px;
    border-radius: 999px;
    border: 1px solid rgba(255, 255, 255, 0.22);
    background: rgba(18, 20, 26, 0.84);
    color: #ffffff;
    font-size: 1.35rem;
    line-height: 1;
    cursor: pointer;
    transition: border-color 0.15s ease, transform 0.12s ease;
  }
  #lightbox-close:hover { border-color: var(--accent); }
  #lightbox-close:active { transform: scale(0.92); }
  #lb-track {
    display: flex;
    width: 100%;
    height: 100%;
    overflow-x: auto;
    overflow-y: hidden;
    scroll-snap-type: x mandatory;
    scroll-behavior: smooth;
    scrollbar-width: none;
    -webkit-overflow-scrolling: touch;
    overscroll-behavior-x: contain;
    transform: scale(0.96);
    transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1);
  }
  #lightbox.active #lb-track {
    transform: scale(1);
  }
  #lb-track::-webkit-scrollbar { display: none; }
  .lb-slide {
    flex: 0 0 100%;
    width: 100%;
    height: 100%;
    scroll-snap-align: center;
    scroll-snap-stop: always;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 58px 56px 52px 56px;
  }
  .lb-slide img {
    max-width: 100%;
    max-height: 100%;
    object-fit: contain;
    border-radius: 10px;
    box-shadow: 0 14px 44px rgba(0, 0, 0, 0.7);
    user-select: none;
    -webkit-user-drag: none;
  }
  .lb-nav {
    position: absolute;
    top: 50%;
    transform: translateY(-50%);
    z-index: 3;
    width: 40px;
    height: 40px;
    border-radius: 999px;
    border: 1px solid rgba(255, 255, 255, 0.18);
    background: rgba(18, 20, 26, 0.76);
    color: #eef0f6;
    font-size: 1.4rem;
    line-height: 1;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    transition: border-color 0.15s ease, color 0.15s ease, transform 0.12s ease, background-color 0.15s ease;
  }
  .lb-nav:hover {
    border-color: var(--accent);
    color: var(--accent);
    background: rgba(18, 20, 26, 0.92);
  }
  .lb-nav:active { transform: translateY(-50%) scale(0.92); }
  #lb-prev { left: 12px; }
  #lb-next { right: 12px; }
  .lb-nav.hidden { display: none; }
  #lightbox-caption {
    position: absolute;
    bottom: 14px;
    left: 16px;
    right: 16px;
    text-align: center;
    color: #d4d7e0;
    font-family: var(--mono);
    font-size: 0.78rem;
    pointer-events: none;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  @media (max-width: 640px) {
    .lb-slide { padding: 54px 12px 46px 12px; }
    .lb-nav { width: 34px; height: 34px; font-size: 1.2rem; background: rgba(18, 20, 26, 0.62); }
    #lb-prev { left: 6px; }
    #lb-next { right: 6px; }
  }
  @media (max-width: 640px) {
    html { font-size: 15.5px; }
    #top-bar { padding: 6px 8px; }
    .top-bar-inner { gap: 5px; }
    .bar-left { gap: 5px; }
    .bar-btn { padding: 4px 9px; font-size: 0.78rem; }
    .turn-counter { padding: 4px 9px; font-size: 0.77rem; }
    .turn-counter .tc-prefix { display: none; }
    .container { padding: 10px 10px 56px 10px; }
    .user-bubble, .user-media { max-width: 92%; }
    .user-bubble { padding: 9px 13px; }
    .trace-body { padding-left: 10px; }
    pre { padding: 8px 9px; }
  }"""
