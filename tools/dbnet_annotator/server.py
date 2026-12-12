"""
OFPHIL Stage 2 — Lightweight Local DBNet 4-Point Polygon Annotation Interface.

Reads and auto-saves directly to:
  - data/processed/stage2_dbnet_val_30_gt_template.json  (30 validation docs)
  - data/processed/stage2_dbnet_test_30_gt_template.json (30 independent test docs)

Zero external dependencies, zero DBNet predictions (100% human-verified GT).
Launch: .\venv312\Scripts\python.exe tools\dbnet_annotator\server.py
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[2]
SPLITS = {
    "val": ROOT / "data/processed/stage2_dbnet_val_30_gt_template.json",
    "test": ROOT / "data/processed/stage2_dbnet_test_30_gt_template.json",
}

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>OFPHIL DBNet 4-Point Polygon Annotator</title>
<style>
  * { box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
  body { margin: 0; display: flex; height: 100vh; background: #12141a; color: #e6e8ee; overflow: hidden; }
  #left { flex: 1; display: flex; flex-direction: column; min-width: 0; }
  #toolbar { display: flex; align-items: center; gap: 8px; padding: 8px 12px; background: #1c1f28; border-bottom: 1px solid #2d3240; flex-wrap: wrap; }
  #canvas-wrap { flex: 1; position: relative; overflow: hidden; cursor: crosshair; background: #0b0d12; }
  canvas { display: block; width: 100%; height: 100%; }
  #right { width: 360px; background: #181b23; border-left: 1px solid #2d3240; display: flex; flex-direction: column; }
  .panel { padding: 10px 12px; border-bottom: 1px solid #2d3240; }
  #regions-list { flex: 1; overflow-y: auto; padding: 8px; }
  .reg-card { background: #222634; border: 1px solid #32384b; border-radius: 6px; padding: 8px; margin-bottom: 8px; }
  .reg-card.active { border-color: #4ea1ff; }
  button, select, input[type=text] { background: #262b38; color: #e6e8ee; border: 1px solid #3a4154; border-radius: 4px; padding: 5px 9px; font-size: 13px; }
  button:hover { background: #32394a; cursor: pointer; }
  button.primary { background: #2563eb; border-color: #3b82f6; }
  button.danger { background: #7f1d1d; border-color: #b91c1c; }
  .badge { font-size: 11px; padding: 2px 6px; border-radius: 10px; font-weight: 600; }
  .badge.printed { background: #1e3a5f; color: #7cc4ff; }
  .badge.handwritten { background: #4a2c11; color: #ffb86c; }
  .status-ok { color: #4ade80; font-size: 12px; }
  .muted { color: #94a3b8; font-size: 12px; }
  .row { display: flex; gap: 6px; align-items: center; margin-top: 6px; }
</style>
</head>
<body>
<div id="left">
  <div id="toolbar">
    <select id="splitSel">
      <option value="val">Validation Split (30)</option>
      <option value="test">Independent Test Split (30)</option>
    </select>
    <button id="prevBtn">◀ Prev</button>
    <span id="docCounter">0 / 0</span>
    <button id="nextBtn">Next ▶</button>
    <button id="zoomInBtn">Zoom +</button>
    <button id="zoomOutBtn">Zoom −</button>
    <button id="fitBtn">Fit</button>
    <button id="undoPtBtn">Undo Pt (Esc)</button>
    <label style="margin-left:auto; display:flex; align-items:center; gap:5px; font-size:13px;">
      <input type="checkbox" id="verifiedChk"> Human Verified
    </label>
    <span id="saveStatus" class="status-ok">Saved</span>
  </div>
  <div id="canvas-wrap"><canvas id="cv"></canvas></div>
</div>

<div id="right">
  <div class="panel">
    <div id="docTitle" style="font-weight:600; font-size:14px;">—</div>
    <div id="progressTxt" class="muted" style="margin-top:4px;">Verified: 0 / 30</div>
    <div class="muted" style="margin-top:4px;">Left-click 4 corners = polygon · Wheel = zoom · Right-drag = pan</div>
  </div>
  <div class="panel">
    <div style="font-size:12px; font-weight:600; margin-bottom:4px;">Default Label for New Polygon</div>
    <div class="row">
      <label><input type="radio" name="defType" value="printed" checked> Printed</label>
      <label><input type="radio" name="defType" value="handwritten"> Handwritten</label>
    </div>
  </div>
  <div id="regions-list"></div>
</div>

<script>
const cv = document.getElementById('cv');
const ctx = cv.getContext('2d');
let split = 'val', docs = [], idx = 0, img = new Image();
let scale = 1, offX = 0, offY = 0, dragging = false, dragX = 0, dragY = 0;
let curPts = [], selectedIdx = -1;

async function loadSplit(sp) {
  split = sp;
  const res = await fetch('/api/docs?split=' + sp);
  docs = await res.json();
  idx = 0;
  loadDoc();
}

function loadDoc() {
  curPts = []; selectedIdx = -1;
  const d = docs[idx];
  document.getElementById('docCounter').textContent = `${idx + 1} / ${docs.length}`;
  document.getElementById('docTitle').textContent = `${d.doc_id} (${d.split})`;
  document.getElementById('verifiedChk').checked = d.annotator_status === 'HUMAN_VERIFIED';
  updateProgress();
  img = new Image();
  img.onload = () => { fitImage(); render(); };
  img.src = '/api/image?path=' + encodeURIComponent(d.image_path);
  renderList();
}

function updateProgress() {
  const done = docs.filter(d => d.annotator_status === 'HUMAN_VERIFIED').length;
  document.getElementById('progressTxt').textContent = `Human Verified: ${done} / ${docs.length} | Regions on doc: ${(docs[idx].regions || []).length}`;
}

function fitImage() {
  cv.width = cv.parentElement.clientWidth;
  cv.height = cv.parentElement.clientHeight;
  if (!img.width) return;
  scale = Math.min((cv.width - 20) / img.width, (cv.height - 20) / img.height);
  offX = (cv.width - img.width * scale) / 2;
  offY = (cv.height - img.height * scale) / 2;
}

function toImg(cx, cy) { return [Math.round((cx - offX) / scale), Math.round((cy - offY) / scale)]; }
function toScr(ix, iy) { return [ix * scale + offX, iy * scale + offY]; }

function render() {
  ctx.clearRect(0, 0, cv.width, cv.height);
  if (img.width) ctx.drawImage(img, offX, offY, img.width * scale, img.height * scale);
  const regs = docs[idx]?.regions || [];
  regs.forEach((r, i) => {
    const pts = r.polygon;
    if (!pts || pts.length < 3) return;
    ctx.beginPath();
    pts.forEach((p, k) => {
      const [sx, sy] = toScr(p[0], p[1]);
      if (k === 0) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy);
    });
    ctx.closePath();
    const isHW = r.script_type === 'handwritten';
    ctx.strokeStyle = i === selectedIdx ? '#ffffff' : (isHW ? '#ff9f43' : '#38bdf8');
    ctx.lineWidth = i === selectedIdx ? 3 : 2;
    ctx.fillStyle = isHW ? 'rgba(255,159,67,0.18)' : 'rgba(56,189,248,0.16)';
    ctx.fill(); ctx.stroke();
    const [lx, ly] = toScr(pts[0][0], pts[0][1]);
    ctx.fillStyle = '#fff'; ctx.font = '12px sans-serif';
    ctx.fillText(`#${i + 1}`, lx + 3, ly - 3);
  });
  if (curPts.length) {
    ctx.beginPath();
    curPts.forEach((p, k) => {
      const [sx, sy] = toScr(p[0], p[1]);
      if (k === 0) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy);
    });
    ctx.strokeStyle = '#4ade80'; ctx.lineWidth = 2; ctx.stroke();
    curPts.forEach(p => {
      const [sx, sy] = toScr(p[0], p[1]);
      ctx.fillStyle = '#4ade80'; ctx.beginPath(); ctx.arc(sx, sy, 4, 0, Math.PI * 2); ctx.fill();
    });
  }
}

function renderList() {
  const el = document.getElementById('regions-list');
  const regs = docs[idx]?.regions || [];
  el.innerHTML = '';
  regs.forEach((r, i) => {
    const div = document.createElement('div');
    div.className = 'reg-card' + (i === selectedIdx ? ' active' : '');
    div.innerHTML = `
      <div class="row" style="justify-content:space-between; margin-top:0;">
        <span><b>#${i + 1}</b> <span class="badge ${r.script_type}">${r.script_type}</span></span>
        <button class="danger" onclick="delRegion(${i})">Delete</button>
      </div>
      <div class="row">
        <select onchange="setType(${i}, this.value)">
          <option value="printed" ${r.script_type==='printed'?'selected':''}>printed</option>
          <option value="handwritten" ${r.script_type==='handwritten'?'selected':''}>handwritten</option>
        </select>
        <input type="text" id="tr_${i}" style="flex:1" placeholder="Exact transcription..." value="${(r.transcription||'').replace(/"/g,'&quot;')}" oninput="setTrans(${i}, this.value)">
      </div>`;
    div.onclick = (e) => { if (e.target.tagName !== 'BUTTON') { selectedIdx = i; render(); } };
    el.appendChild(div);
  });
  updateProgress();
}

async function autoSave() {
  document.getElementById('saveStatus').textContent = 'Saving...';
  await fetch('/api/save?split=' + split, {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(docs)
  });
  document.getElementById('saveStatus').textContent = 'Saved';
  updateProgress();
}

window.delRegion = (i) => { docs[idx].regions.splice(i, 1); selectedIdx = -1; render(); renderList(); autoSave(); };
window.setType = (i, v) => { docs[idx].regions[i].script_type = v; render(); renderList(); autoSave(); };
window.setTrans = (i, v) => { docs[idx].regions[i].transcription = v; autoSave(); };

cv.addEventListener('contextmenu', e => e.preventDefault());
cv.addEventListener('mousedown', e => {
  if (e.button === 2) { dragging = true; dragX = e.clientX - offX; dragY = e.clientY - offY; return; }
  if (e.button !== 0) return;
  const rect = cv.getBoundingClientRect();
  const pt = toImg(e.clientX - rect.left, e.clientY - rect.top);
  curPts.push(pt);
  if (curPts.length === 4) {
    const defType = document.querySelector('input[name="defType"]:checked').value;
    docs[idx].regions.push({ polygon: curPts, script_type: defType, transcription: '' });
    selectedIdx = docs[idx].regions.length - 1;
    curPts = [];
    renderList(); autoSave();
    const inp = document.getElementById('tr_' + selectedIdx);
    if (inp) inp.focus();
  }
  render();
});
window.addEventListener('mousemove', e => { if (dragging) { offX = e.clientX - dragX; offY = e.clientY - dragY; render(); } });
window.addEventListener('mouseup', () => dragging = false);
cv.addEventListener('wheel', e => {
  e.preventDefault();
  const rect = cv.getBoundingClientRect();
  const mx = e.clientX - rect.left, my = e.clientY - rect.top;
  const factor = e.deltaY < 0 ? 1.15 : 0.87;
  offX = mx - (mx - offX) * factor;
  offY = my - (my - offY) * factor;
  scale *= factor;
  render();
});
window.addEventListener('keydown', e => {
  if (e.key === 'Escape') { curPts = []; render(); }
});
document.getElementById('splitSel').onchange = e => loadSplit(e.target.value);
document.getElementById('prevBtn').onclick = () => { if (idx > 0) { idx--; loadDoc(); } };
document.getElementById('nextBtn').onclick = () => { if (idx < docs.length - 1) { idx++; loadDoc(); } };
document.getElementById('zoomInBtn').onclick = () => { scale *= 1.2; render(); };
document.getElementById('zoomOutBtn').onclick = () => { scale /= 1.2; render(); };
document.getElementById('fitBtn').onclick = () => { fitImage(); render(); };
document.getElementById('undoPtBtn').onclick = () => { curPts.pop(); render(); };
document.getElementById('verifiedChk').onchange = e => {
  docs[idx].annotator_status = e.target.checked ? 'HUMAN_VERIFIED' : 'PENDING_HUMAN_ANNOTATION';
  autoSave();
};
window.addEventListener('resize', () => { fitImage(); render(); });
loadSplit('val');
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        if parsed.path == "/":
            return self._send(200, HTML_PAGE.encode("utf-8"), "text/html; charset=utf-8")
        if parsed.path == "/api/docs":
            sp = qs.get("split", ["val"])[0]
            p = SPLITS.get(sp, SPLITS["val"])
            return self._send(200, p.read_bytes(), "application/json")
        if parsed.path == "/api/image":
            rel = qs.get("path", [""])[0]
            img_path = (ROOT / rel).resolve()
            if not str(img_path).startswith(str(ROOT.resolve())) or not img_path.is_file():
                return self._send(404, b"Not found", "text/plain")
            ctype = mimetypes.guess_type(str(img_path))[0] or "image/jpeg"
            return self._send(200, img_path.read_bytes(), ctype)
        return self._send(404, b"Not found", "text/plain")

    def do_POST(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        if parsed.path == "/api/save":
            sp = qs.get("split", ["val"])[0]
            p = SPLITS.get(sp)
            if p is None:
                return self._send(400, b"Invalid split", "text/plain")
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            return self._send(200, b'{"ok":true}', "application/json")
        return self._send(404, b"Not found", "text/plain")


def main() -> None:
    parser = argparse.ArgumentParser(description="OFPHIL Local DBNet 4-Point Polygon Annotator")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    url = f"http://127.0.0.1:{args.port}/"
    print(f"OFPHIL DBNet Annotator running at {url} (Ctrl+C to stop)")
    if not args.no_browser:
        webbrowser.open(url)
    HTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
