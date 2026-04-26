"""
Web demo server for the crash classifier.
Usage: python3 demo_server.py [port]   (default 5000)
Open http://<board-ip>:5000 in your browser.
Requires: flask  (pip install flask)
"""
import sys
import threading
import time
from pathlib import Path

import cv2
import numpy as np
from flask import Flask, Response, jsonify, render_template_string, request

from infer import load_model, predict

DEMO_DIR = Path(__file__).parent / "demo_videos"
DEFAULT_PORT = 5000

MODELS = {
    "good_conditions": Path(__file__).parent / "crash_classifier_good_conditions_int8_edgetpu.tflite",
    "bad_conditions":  Path(__file__).parent / "crash_classifier_bad_conditions_int8_edgetpu.tflite",
}

app = Flask(__name__)
interp = None
active_model = None

_lock = threading.Lock()
_state = {
    "frame_jpeg": None,
    "result": {},
    "label": "",
    "frame_idx": 0,
    "total_frames": 0,
    "video": "",
    "playing": False,
    "model": "",
}
_player_thread = None
_stop_event = threading.Event()


def _draw_overlay(frame: np.ndarray, label: str, result: dict) -> np.ndarray:
    out = frame.copy()
    color = (0, 0, 220) if label == "crash" else (0, 200, 0)
    cv2.rectangle(out, (0, 0), (out.shape[1], 115), (0, 0, 0), -1)
    cv2.putText(out, label.upper(), (15, 58),
                cv2.FONT_HERSHEY_SIMPLEX, 1.8, color, 3, cv2.LINE_AA)
    for i, (cls, prob) in enumerate(result.items()):
        bar_color = (0, 0, 220) if cls == "crash" else (0, 200, 0)
        cv2.rectangle(out, (15, 70 + i * 30), (15 + int(prob * 280), 92 + i * 30), bar_color, -1)
        cv2.putText(out, f"{cls}  {prob:.3f}", (305, 87 + i * 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (220, 220, 220), 1, cv2.LINE_AA)
    return out


def _play(video_path: Path, stop: threading.Event):
    cap = cv2.VideoCapture(str(video_path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 10
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frame_time = 1.0 / fps

    with _lock:
        _state.update(playing=True, frame_idx=0, total_frames=total,
                      video=video_path.name)

    while not stop.is_set():
        t0 = time.perf_counter()
        ok, frame = cap.read()
        if not ok:
            break

        result = predict(interp, frame_bgr=frame)
        label = max(result, key=result.get)

        _, jpeg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 82])

        with _lock:
            _state["frame_jpeg"] = jpeg.tobytes()
            _state["result"] = result
            _state["label"] = label
            _state["frame_idx"] += 1

        elapsed = time.perf_counter() - t0
        remaining = frame_time - elapsed
        if remaining > 0:
            time.sleep(remaining)

    cap.release()
    with _lock:
        _state["playing"] = False


def _list_videos():
    """Return {condition: [filename, ...]} for all subfolders."""
    exts = ("*.mp4", "*.avi", "*.mkv", "*.mov")
    groups = {}
    for sub in sorted(DEMO_DIR.iterdir()):
        if not sub.is_dir():
            continue
        files = sorted(p.name for ext in exts for p in sub.glob(ext))
        if files:
            groups[sub.name] = files
    return groups


HTML = r"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>Coral Crash Classifier Demo</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { background: #111; color: #eee; font-family: monospace; display: flex; height: 100vh; overflow: hidden; }

    /* ── main content ── */
    #main { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 16px; gap: 8px; min-width: 0; }

    /* ── meta cards row ── */
    #meta { display: flex; gap: 8px; flex-shrink: 0; }
    .card { background: #1a1a1a; border-radius: 8px; padding: 10px 14px; flex: 1; }
    .card-title { font-size: 0.62rem; color: #555; text-transform: uppercase; letter-spacing: 2px; margin-bottom: 4px; }
    #card-label .card-value { font-size: 1.8rem; font-weight: bold; text-transform: uppercase; }
    .crash    { color: #ff4444; }
    .no_crash { color: #44cc77; }
    .bar-bg   { background: #2d2d2d; border-radius: 4px; height: 8px; overflow: hidden; margin-top: 5px; }
    .bar-fill { height: 100%; border-radius: 4px; transition: width 0.12s ease; width: 0%; }
    .fill-crash    { background: #ff4444; }
    .fill-no_crash { background: #44cc77; }
    .card-prob { font-size: 1rem; font-weight: bold; margin-bottom: 1px; }

    /* ── video ── */
    #stream { max-width: 100%; max-height: 55vh; border-radius: 8px; display: block; }

    /* ── graph ── */
    #graph { height: 68px; border-radius: 6px; background: #1a1a1a; display: block; flex-shrink: 0; }

    /* ── sidebar ── */
    #right { width: 260px; background: #1a1a1a; padding: 20px; display: flex; flex-direction: column; gap: 20px; overflow-y: auto; flex-shrink: 0; }
    h2 { font-size: 0.65rem; color: #555; text-transform: uppercase; letter-spacing: 2px; margin-bottom: 8px; }
    h3 { font-size: 0.6rem; color: #333; text-transform: uppercase; letter-spacing: 1px; margin: 10px 0 5px; }
    #videos { display: flex; flex-direction: column; gap: 4px; }
    .vbtn { background: #252525; border: 1px solid #2e2e2e; color: #aaa; padding: 8px 10px;
            border-radius: 6px; cursor: pointer; text-align: left; font-family: monospace;
            font-size: 0.75rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; width: 100%; }
    .vbtn:hover  { background: #2a2a2a; border-color: #444; color: #ccc; }
    .vbtn.active { border-color: #44cc77; color: #44cc77; }
    .model-btns { display: flex; gap: 6px; }
    .mbtn { flex: 1; background: #252525; border: 1px solid #2e2e2e; color: #777;
            padding: 8px 4px; border-radius: 6px; cursor: pointer; font-family: monospace;
            font-size: 0.68rem; text-align: center; }
    .mbtn:hover { background: #2a2a2a; border-color: #444; color: #aaa; }
    .mbtn.active { border-color: #4488ff; color: #4488ff; background: #161e2e; }
    #progress { font-size: 0.7rem; color: #444; margin-top: auto; line-height: 1.6; }
  </style>
</head>
<body>
  <div id="main">
    <div id="meta">
      <div class="card" id="card-label">
        <div class="card-title">Classification</div>
        <div class="card-value" id="label">—</div>
      </div>
      <div class="card">
        <div class="card-title">Crash</div>
        <div class="card-prob crash" id="v-crash">—</div>
        <div class="bar-bg"><div class="bar-fill fill-crash" id="b-crash"></div></div>
      </div>
      <div class="card">
        <div class="card-title">No crash</div>
        <div class="card-prob no_crash" id="v-nocrash">—</div>
        <div class="bar-bg"><div class="bar-fill fill-no_crash" id="b-nocrash"></div></div>
      </div>
    </div>
    <img id="stream" src="/stream">
    <canvas id="graph"></canvas>
  </div>

  <div id="right">
    <div>
      <h2>Model</h2>
      <div class="model-btns">
        {% for name in models %}
        <button class="mbtn {% if name == active_model %}active{% endif %}"
                id="mbtn-{{ name }}" onclick="switchModel('{{ name }}')">
          {{ name.replace('_', ' ') }}
        </button>
        {% endfor %}
      </div>
    </div>
    <div>
      <h2>Demo Videos</h2>
      <div id="videos">
        {% for condition, files in videos.items() %}
        <h3>{{ condition.replace('_', ' ') }}</h3>
        {% for f in files %}
        <button class="vbtn" onclick="play(this, '{{ condition }}/{{ f }}')">{{ f }}</button>
        {% endfor %}
        {% endfor %}
        {% if not videos %}
        <span style="color:#333;font-size:0.75rem">No videos found.</span>
        {% endif %}
      </div>
    </div>
    <div id="progress"></div>
  </div>

  <script>
    const HISTORY = 50;
    const img    = document.getElementById('stream');
    const meta   = document.getElementById('meta');
    const canvas = document.getElementById('graph');
    const ctx    = canvas.getContext('2d');

    // pre-allocate fixed-length arrays — no resizing during playback
    let hCrash   = new Array(HISTORY).fill(null);
    let hNocrash = new Array(HISTORY).fill(null);
    let histIdx  = 0;

    function syncWidths() {
      const w = img.offsetWidth;
      if (w > 0 && canvas.width !== w) {
        canvas.width  = w;
        canvas.height = 68;
        meta.style.width   = w + 'px';
        canvas.style.width = w + 'px';
        drawGraph();
      }
    }
    new ResizeObserver(syncWidths).observe(img);

    function drawGraph() {
      const W = canvas.width, H = canvas.height;
      if (!W || !H) return;
      ctx.clearRect(0, 0, W, H);

      ctx.strokeStyle = '#222'; ctx.lineWidth = 1;
      [0.25, 0.5, 0.75].forEach(v => {
        const y = Math.round(H - v * H) + 0.5;
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
      });

      const step = W / (HISTORY - 1);
      function drawLine(data, color) {
        ctx.strokeStyle = color; ctx.lineWidth = 2;
        ctx.beginPath();
        let started = false;
        data.forEach((v, i) => {
          if (v === null) return;
          const x = i * step, y = H - v * H;
          if (!started) { ctx.moveTo(x, y); started = true; }
          else ctx.lineTo(x, y);
        });
        if (started) ctx.stroke();
      }

      drawLine(hNocrash, '#44cc77');
      drawLine(hCrash,   '#ff4444');
    }

    let active = null;
    function play(btn, path) {
      if (active) active.classList.remove('active');
      btn.classList.add('active');
      active = btn;
      hCrash   = new Array(HISTORY).fill(null);
      hNocrash = new Array(HISTORY).fill(null);
      histIdx  = 0;
      drawGraph();
      fetch('/play?video=' + encodeURIComponent(path), { method: 'POST' });
    }
    function switchModel(name) {
      fetch('/model?name=' + encodeURIComponent(name), { method: 'POST' })
        .then(r => r.json()).then(() => {
          document.querySelectorAll('.mbtn').forEach(b => b.classList.remove('active'));
          document.getElementById('mbtn-' + name).classList.add('active');
        });
    }
    function poll() {
      fetch('/status').then(r => r.json()).then(s => {
        const lbl = document.getElementById('label');
        lbl.textContent = s.label || '—';
        lbl.className = 'card-value ' + (s.label || '');
        const r = s.result || {}, c = r.crash ?? 0, n = r.no_crash ?? 0;
        document.getElementById('b-crash').style.width   = (c * 100) + '%';
        document.getElementById('b-nocrash').style.width = (n * 100) + '%';
        document.getElementById('v-crash').textContent   = c.toFixed(3);
        document.getElementById('v-nocrash').textContent = n.toFixed(3);
        if (s.total_frames > 0)
          document.getElementById('progress').textContent =
            s.video + '\n' + s.frame_idx + ' / ' + s.total_frames;
        if (s.playing && histIdx < HISTORY) {
          hCrash[histIdx]   = c;
          hNocrash[histIdx] = n;
          histIdx++;
          drawGraph();
        }
      }).catch(() => {});
    }
    setInterval(poll, 150);
  </script>
</body>
</html>"""


@app.route("/")
def index():
    return render_template_string(HTML,
        videos=_list_videos(),
        models=list(MODELS.keys()),
        active_model=active_model,
    )


@app.route("/stream")
def stream():
    def generate():
        blank = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.putText(blank, "Select a video to play", (120, 240),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (80, 80, 80), 2)
        _, enc = cv2.imencode(".jpg", blank)
        blank_bytes = enc.tobytes()
        while True:
            with _lock:
                data = _state["frame_jpeg"]
            payload = data if data is not None else blank_bytes
            yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + payload + b"\r\n"
            time.sleep(1 / 30)

    return Response(generate(), mimetype="multipart/x-mixed-replace; boundary=frame")


@app.route("/play", methods=["POST"])
def play():
    global _player_thread, _stop_event
    name = request.args.get("video", "")
    path = DEMO_DIR / name
    if not path.is_file():
        return jsonify(error="not found"), 404

    _stop_event.set()
    if _player_thread and _player_thread.is_alive():
        _player_thread.join(timeout=2.0)

    _stop_event = threading.Event()
    _player_thread = threading.Thread(target=_play, args=(path, _stop_event), daemon=True)
    _player_thread.start()
    return jsonify(ok=True)


@app.route("/model", methods=["POST"])
def switch_model():
    global interp, active_model
    name = request.args.get("name", "")
    if name not in MODELS:
        return jsonify(error="unknown model"), 400

    _stop_event.set()
    if _player_thread and _player_thread.is_alive():
        _player_thread.join(timeout=2.0)

    print(f"Switching to {name} model…")
    interp = load_model(MODELS[name])
    active_model = name
    with _lock:
        _state["model"] = name
        _state["frame_jpeg"] = None
    print(f"Model loaded: {name}")
    return jsonify(ok=True, model=name)


@app.route("/status")
def status():
    with _lock:
        return jsonify({k: v for k, v in _state.items() if k != "frame_jpeg"})


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PORT
    active_model = "good_conditions"
    print(f"Loading {active_model} model…")
    interp = load_model(MODELS[active_model])
    _state["model"] = active_model
    print("Model loaded (EdgeTPU)\n")
    DEMO_DIR.mkdir(exist_ok=True)
    print(f"Demo videos folder : {DEMO_DIR}")
    print(f"Open in browser    : http://<board-ip>:{port}\n")
    app.run(host="0.0.0.0", port=port, threaded=True)
