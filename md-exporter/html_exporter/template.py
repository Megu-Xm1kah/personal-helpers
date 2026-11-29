"""HTML document shell assembly: CSS/JS constants and wrap_html_document()."""
from .security import esc
from .styles_base import CSS_BASE
from .styles_components import CSS_COMPONENTS

CLIENT_JS = """function toggleSimpleMode() {
  const isSimple = document.body.classList.toggle('simple-mode');
  const btn = document.getElementById('simple-toggle');
  const lbl = document.getElementById('simple-label');
  btn.setAttribute('aria-pressed', isSimple ? 'true' : 'false');
  lbl.textContent = isSimple ? 'Simple: ON' : 'Simple Mode';
  refreshTurnJump();
}
function toggleAllWork() {
  const groups = Array.from(document.querySelectorAll('details.work-group, details.trace-row'));
  if (!groups.length) return;
  const anyWorkOpen = Array.from(document.querySelectorAll('details.work-group')).some(d => d.open);
  if (anyWorkOpen) {
    groups.forEach(d => { d.open = false; });
    document.getElementById('work-toggle').textContent = 'Expand Work';
  } else {
    document.querySelectorAll('details.work-group, details.assistant-turn > details.trace-row').forEach(d => { d.open = true; });
    document.getElementById('work-toggle').textContent = 'Collapse Work';
  }
  scheduleTurnCounter();
}
function getVisibleTurns() {
  const isSimple = document.body.classList.contains('simple-mode');
  return Array.from(document.querySelectorAll('section.user-row')).filter(
    t => !(isSimple && t.classList.contains('meta-only'))
  );
}
function getActiveTurnIndex(turns) {
  if (!turns || !turns.length) return -1;
  if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 24) {
    return turns.length - 1;
  }
  const triggerY = Math.max(180, Math.round(window.innerHeight * 0.38));
  let activeIdx = 0;
  for (let i = 0; i < turns.length; i++) {
    const top = turns[i].getBoundingClientRect().top;
    if (top <= triggerY) activeIdx = i;
    else break;
  }
  return activeIdx;
}
function getActiveTurnId() {
  const turns = getVisibleTurns();
  const idx = getActiveTurnIndex(turns);
  return idx >= 0 ? turns[idx].id : '';
}
function updateTurnCounter() {
  const turns = getVisibleTurns();
  const total = turns.length;
  const activeIdx = getActiveTurnIndex(turns);
  const curEl = document.getElementById('tc-cur');
  const totEl = document.getElementById('tc-total');
  if (curEl) curEl.textContent = total ? String(activeIdx + 1) : '0';
  if (totEl) totEl.textContent = String(total);
  const activeId = activeIdx >= 0 ? turns[activeIdx].id : '';
  const menu = document.getElementById('jump-menu');
  if (menu && menu.classList.contains('open')) {
    menu.querySelectorAll('.jump-item').forEach((item) => {
      item.classList.toggle('active', item.getAttribute('data-target') === activeId);
    });
  }
}
let _turnRaf = 0;
function scheduleTurnCounter() {
  if (_turnRaf) return;
  _turnRaf = requestAnimationFrame(() => {
    _turnRaf = 0;
    updateTurnCounter();
  });
}
function refreshTurnJump() {
  const menu = document.getElementById('jump-menu');
  const turns = getVisibleTurns();
  menu.innerHTML = '';
  const activeIdx = getActiveTurnIndex(turns);
  const activeId = activeIdx >= 0 ? turns[activeIdx].id : '';
  turns.forEach((t, idx) => {
    const raw = t.getAttribute('data-turn-label') || t.id;
    const colonIdx = raw.indexOf(':');
    const numTxt = t.id.replace('turn-', '') || String(idx + 1);
    const labelTxt = colonIdx >= 0 ? raw.slice(colonIdx + 1).trim() : raw;
    const item = document.createElement('button');
    item.type = 'button';
    item.className = 'jump-item' + (t.id === activeId ? ' active' : '');
    item.setAttribute('role', 'menuitem');
    item.setAttribute('data-target', t.id);
    const numSpan = document.createElement('span');
    numSpan.className = 'jump-num';
    numSpan.textContent = numTxt;
    const txtSpan = document.createElement('span');
    txtSpan.className = 'jump-txt';
    txtSpan.textContent = labelTxt;
    item.appendChild(numSpan);
    item.appendChild(txtSpan);
    item.onclick = () => {
      closeJumpMenu();
      t.scrollIntoView({ behavior: 'smooth', block: 'start' });
    };
    menu.appendChild(item);
  });
  updateTurnCounter();
}
function toggleJumpMenu(ev) {
  if (ev) ev.stopPropagation();
  const menu = document.getElementById('jump-menu');
  const btn = document.getElementById('turn-counter');
  const willOpen = !menu.classList.contains('open');
  if (willOpen) {
    refreshTurnJump();
    menu.classList.add('open');
    btn.setAttribute('aria-expanded', 'true');
    const act = menu.querySelector('.jump-item.active');
    if (act) act.scrollIntoView({ block: 'nearest' });
  } else {
    closeJumpMenu();
  }
}
function closeJumpMenu() {
  const menu = document.getElementById('jump-menu');
  const btn = document.getElementById('turn-counter');
  if (menu) menu.classList.remove('open');
  if (btn) btn.setAttribute('aria-expanded', 'false');
}
function copyText(txt, btn, labelDone) {
  const done = () => {
    const old = btn.textContent;
    btn.textContent = labelDone || 'Copied!';
    setTimeout(() => { btn.textContent = old; }, 1200);
  };
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(txt).then(done).catch(() => fallbackCopy(txt, done));
  } else {
    fallbackCopy(txt, done);
  }
}
function copyCode(btn) {
  const code = btn.parentElement.querySelector('code');
  copyText(code ? code.textContent : '', btn, 'Copied!');
}
function copyPath(btn) {
  copyText(btn.getAttribute('data-path') || '', btn, 'Copied!');
}
function fallbackCopy(txt, cb) {
  const ta = document.createElement('textarea');
  ta.value = txt;
  ta.style.position = 'fixed';
  ta.style.opacity = '0';
  document.body.appendChild(ta);
  ta.select();
  try { document.execCommand('copy'); } catch (e) {}
  document.body.removeChild(ta);
  cb();
}
let _lbItems = [];
let _lbIdx = 0;
let _lbRaf = 0;
let _lbTouchX = 0;
let _lbTouchEdge = 0;

function _syncLightboxUI(idx) {
  if (!_lbItems.length) return;
  _lbIdx = Math.max(0, Math.min(_lbItems.length - 1, idx));
  const curEl = document.getElementById('lb-cur');
  const totEl = document.getElementById('lb-tot');
  const capEl = document.getElementById('lightbox-caption');
  if (curEl) curEl.textContent = String(_lbIdx + 1);
  if (totEl) totEl.textContent = String(_lbItems.length);
  if (capEl) capEl.textContent = _lbItems[_lbIdx].caption || '';
}

function _renderLightbox(items, startIdx) {
  _lbItems = items || [];
  if (!_lbItems.length) return;
  const lb = document.getElementById('lightbox');
  const track = document.getElementById('lb-track');
  const prevBtn = document.getElementById('lb-prev');
  const nextBtn = document.getElementById('lb-next');
  track.innerHTML = '';
  _lbItems.forEach((it) => {
    const slide = document.createElement('div');
    slide.className = 'lb-slide';
    slide.onclick = (ev) => { if (ev.target === slide) closeLightbox(); };
    const img = document.createElement('img');
    img.src = it.src;
    img.alt = it.caption || '';
    img.draggable = false;
    slide.appendChild(img);
    track.appendChild(slide);
  });
  const single = _lbItems.length <= 1;
  if (prevBtn) prevBtn.classList.toggle('hidden', single);
  if (nextBtn) nextBtn.classList.toggle('hidden', single);

  const idx = Math.max(0, Math.min(_lbItems.length - 1, startIdx || 0));
  lb.classList.add('active');
  document.body.classList.add('lb-open');
  _syncLightboxUI(idx);
  requestAnimationFrame(() => {
    track.scrollTo({ left: idx * track.clientWidth, behavior: 'auto' });
  });
}

function openGallery(btn, startIdx) {
  const imgs = Array.from(btn.querySelectorAll('img.pill-thumb'));
  const items = imgs.map((im) => ({ src: im.src, caption: im.alt || '' }));
  _renderLightbox(items, startIdx || 0);
}

function openLightbox(src, caption) {
  _renderLightbox([{ src, caption: caption || '' }], 0);
}

function goToSlide(idx, smooth) {
  const n = _lbItems.length;
  if (!n) return;
  const target = ((idx % n) + n) % n;
  const track = document.getElementById('lb-track');
  _syncLightboxUI(target);
  if (track) {
    track.scrollTo({ left: target * track.clientWidth, behavior: smooth ? 'smooth' : 'auto' });
  }
}

function stepGallery(delta) {
  goToSlide(_lbIdx + delta, true);
}

function closeLightbox() {
  const lb = document.getElementById('lightbox');
  lb.classList.remove('active');
  document.body.classList.remove('lb-open');
  setTimeout(() => {
    if (!lb.classList.contains('active')) {
      const track = document.getElementById('lb-track');
      if (track) track.innerHTML = '';
      _lbItems = [];
    }
  }, 220);
}

document.addEventListener('click', (e) => {
  const wrap = document.querySelector('.jump-wrap');
  if (wrap && !wrap.contains(e.target)) closeJumpMenu();
});
document.addEventListener('keydown', (e) => {
  const lb = document.getElementById('lightbox');
  const lbOpen = lb && lb.classList.contains('active');
  if (lbOpen) {
    if (e.key === 'ArrowLeft') { e.preventDefault(); stepGallery(-1); return; }
    if (e.key === 'ArrowRight') { e.preventDefault(); stepGallery(1); return; }
  }
  if (e.key === 'Escape') {
    closeLightbox();
    closeJumpMenu();
  }
});
window.addEventListener('scroll', scheduleTurnCounter, { passive: true });
window.addEventListener('resize', () => {
  scheduleTurnCounter();
  const lb = document.getElementById('lightbox');
  const track = document.getElementById('lb-track');
  if (lb && lb.classList.contains('active') && track) {
    track.scrollTo({ left: _lbIdx * track.clientWidth, behavior: 'auto' });
  }
}, { passive: true });
document.addEventListener('toggle', scheduleTurnCounter, true);
document.addEventListener('DOMContentLoaded', () => {
  refreshTurnJump();
  const track = document.getElementById('lb-track');
  if (track) {
    track.addEventListener('scroll', () => {
      if (_lbRaf) return;
      _lbRaf = requestAnimationFrame(() => {
        _lbRaf = 0;
        const w = track.clientWidth || 1;
        const idx = Math.round(track.scrollLeft / w);
        if (idx !== _lbIdx) _syncLightboxUI(idx);
      });
    }, { passive: true });
    track.addEventListener('touchstart', (e) => {
      if (!e.touches || !e.touches.length) return;
      _lbTouchX = e.touches[0].clientX;
      const maxScroll = track.scrollWidth - track.clientWidth;
      if (track.scrollLeft <= 4) _lbTouchEdge = -1;
      else if (track.scrollLeft >= maxScroll - 4) _lbTouchEdge = 1;
      else _lbTouchEdge = 0;
    }, { passive: true });
    track.addEventListener('touchend', (e) => {
      if (_lbItems.length <= 1 || !e.changedTouches || !e.changedTouches.length) return;
      const dx = e.changedTouches[0].clientX - _lbTouchX;
      if (_lbTouchEdge === 1 && dx < -45) goToSlide(0, true);
      else if (_lbTouchEdge === -1 && dx > 45) goToSlide(_lbItems.length - 1, true);
      _lbTouchEdge = 0;
    }, { passive: true });
  }
});"""


def wrap_html_document(title, meta_items, body_html):
    meta_lis = "\n".join(f"<li><strong>{esc(k)}:</strong> {v}</li>" for k, v in meta_items)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} — Session Transcript</title>
<style>
{CSS_BASE}
{CSS_COMPONENTS}
</style>
</head>
<body>
<nav id="top-bar" aria-label="Transcript controls">
  <div class="top-bar-inner">
    <div class="bar-left">
      <button id="simple-toggle" class="bar-btn" type="button" onclick="toggleSimpleMode()" aria-pressed="false" title="Hide thinking, tool calls, and system logs">
        <span class="dot"></span>
        <span id="simple-label">Simple Mode</span>
      </button>
      <button id="work-toggle" class="bar-btn" type="button" onclick="toggleAllWork()" title="Expand or collapse all Worked groups">Expand Work</button>
    </div>
    <div class="jump-wrap">
      <button id="turn-counter" class="turn-counter" type="button" onclick="toggleJumpMenu(event)" aria-expanded="false" aria-haspopup="menu" aria-live="polite" title="Jump to turn">
        <span class="tc-prefix">Turn </span><span id="tc-cur">1</span><span class="tc-sep">/</span><span id="tc-total">1</span><span class="tc-caret">&#9662;</span>
      </button>
      <div id="jump-menu" class="jump-menu" role="menu" aria-label="Jump to turn"></div>
    </div>
  </div>
</nav>
<div class="container">
  <header class="doc-header">
    <h1>Session Transcript — {esc(title)}</h1>
    <ul class="meta-list">
      {meta_lis}
    </ul>
  </header>
  <main>
    {body_html}
  </main>
  <footer class="doc-footer">End of transcript · Self-contained HTML export</footer>
</div>
<div id="scroll-fab" aria-label="Scroll navigation">
  <button type="button" onclick="window.scrollTo({{top:0,behavior:'smooth'}})" title="Scroll to top">&uarr;</button>
  <button type="button" onclick="window.scrollTo({{top:document.body.scrollHeight,behavior:'smooth'}})" title="Scroll to bottom">&darr;</button>
</div>
<div id="lightbox" role="dialog" aria-modal="true" aria-label="Image viewer">
  <div id="lb-top">
    <div id="lb-counter"><span id="lb-cur">1</span> / <span id="lb-tot">1</span></div>
    <button id="lightbox-close" type="button" aria-label="Close" onclick="closeLightbox()">&times;</button>
  </div>
  <button id="lb-prev" class="lb-nav" type="button" aria-label="Previous image" onclick="stepGallery(-1)">&#8249;</button>
  <div id="lb-track"></div>
  <button id="lb-next" class="lb-nav" type="button" aria-label="Next image" onclick="stepGallery(1)">&#8250;</button>
  <div id="lightbox-caption"></div>
</div>
<script>
{CLIENT_JS}
</script>
</body>
</html>
"""
