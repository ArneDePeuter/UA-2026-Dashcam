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

app = Flask(__name__)
interp = None

_lock = threading.Lock()
_state = {
    "frame_jpeg": None,
    "result": {},
    "label": "",
    "frame_idx": 0,
    "total_frames": 0,
    "video": "",
    "playing": False,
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
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frame_time = 1.0 / fps

    with _lock:
        _state.update(playing=True, frame_idx=0, total_frames=total, video=video_path.name)

    while not stop.is_set():
        t0 = time.perf_counter()
        ok, frame = cap.read()
        if not ok:
            break

        result = predict(interp, frame_bgr=frame)
        label = max(result, key=result.get)
        display = _draw_overlay(frame, label, result)
        _, jpeg = cv2.imencode(".jpg", display, [cv2.IMWRITE_JPEG_QUALITY, 82])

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


HTML = r"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>Coral Crash Classifier Demo</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { background: #111; color: #eee; font-family: monospace; display: flex; height: 100vh; overflow: hidden; }
    #left  { flex: 1; display: flex; align-items: center; justify-content: center; padding: 20px; }
    #left img { max-width: 100%; max-height: 100%; border-radius: 8px; object-fit: contain; }
    #right { width: 300px; background: #1a1a1a; padding: 24px; display: flex; flex-direction: column; gap: 24px; overflow-y: auto; }
    h2 { font-size: 0.7rem; color: #666; text-transform: uppercase; letter-spacing: 2px; margin-bottom: 8px; }
    #label { font-size: 2.4rem; font-weight: bold; text-transform: uppercase; min-height: 3rem; }
    .crash    { color: #ff4444; }
    .no_crash { color: #44cc77; }
    .bar-row  { margin-top: 10px; }
    .bar-meta { font-size: 0.8rem; color: #aaa; margin-bottom: 4px; display: flex; justify-content: space-between; }
    .bar-bg   { background: #2d2d2d; border-radius: 4px; height: 16px; overflow: hidden; }
    .bar-fill { height: 100%; border-radius: 4px; transition: width 0.12s ease; }
    .fill-crash    { background: #ff4444; }
    .fill-no_crash { background: #44cc77; }
    #videos { display: flex; flex-direction: column; gap: 8px; }
    .vbtn { background: #252525; border: 1px solid #3a3a3a; color: #ccc; padding: 9px 12px;
            border-radius: 6px; cursor: pointer; text-align: left; font-family: monospace;
            font-size: 0.8rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .vbtn:hover  { background: #2e2e2e; border-color: #555; }
    .vbtn.active { border-color: #44cc77; color: #44cc77; }
    #progress { font-size: 0.75rem; color: #555; margin-top: auto; }
  </style>
</head>
<body>
  <div id="left">
    <img id="stream" src="/stream">
  </div>
  <div id="right">
    <div>
      <h2>Classification</h2>
      <div id="label">—</div>
    </div>
    <div>
      <h2>Probabilities</h2>
      <div class="bar-row">
        <div class="bar-meta"><span>crash</span><span id="v-crash">—</span></div>
        <div class="bar-bg"><div class="bar-fill fill-crash" id="b-crash" style="width:0%"></div></div>
      </div>
      <div class="bar-row">
        <div class="bar-meta"><span>no_crash</span><span id="v-nocrash">—</span></div>
        <div class="bar-bg"><div class="bar-fill fill-no_crash" id="b-nocrash" style="width:0%"></div></div>
      </div>
    </div>
    <div>
      <h2>Demo Videos</h2>
      <div id="videos">
        {% for v in videos %}
        <button class="vbtn" onclick="play(this, '{{ v }}')">{{ v }}</button>
        {% endfor %}
        {% if not videos %}
        <span style="color:#555;font-size:0.8rem">No videos found in demo_videos/</span>
        {% endif %}
      </div>
    </div>
    <div id="progress"></div>
  </div>
  <script>
    let active = null;
    function play(btn, name) {
      if (active) active.classList.remove('active');
      btn.classList.add('active');
      active = btn;
      fetch('/play?video=' + encodeURIComponent(name), { method: 'POST' });
    }
    function poll() {
      fetch('/status').then(r => r.json()).then(s => {
        const lbl = document.getElementById('label');
        if (s.label) { lbl.textContent = s.label; lbl.className = s.label; }
        const r = s.result || {};
        const c = r.crash ?? 0, n = r.no_crash ?? 0;
        document.getElementById('b-crash').style.width    = (c * 100) + '%';
        document.getElementById('b-nocrash').style.width  = (n * 100) + '%';
        document.getElementById('v-crash').textContent    = c.toFixed(3);
        document.getElementById('v-nocrash').textContent  = n.toFixed(3);
        if (s.total_frames > 0)
          document.getElementById('progress').textContent =
            s.video + '\n' + s.frame_idx + ' / ' + s.total_frames;
      }).catch(() => {});
    }
    setInterval(poll, 150);
  </script>
</body>
</html>"""


@app.route("/")
def index():
    exts = ("*.mp4", "*.avi", "*.mkv", "*.mov")
    videos = sorted(p.name for ext in exts for p in DEMO_DIR.glob(ext))
    return render_template_string(HTML, videos=videos)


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


@app.route("/status")
def status():
    with _lock:
        return jsonify({k: v for k, v in _state.items() if k != "frame_jpeg"})


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PORT
    print("Loading model…")
    interp = load_model()
    print("Model loaded (EdgeTPU)\n")
    DEMO_DIR.mkdir(exist_ok=True)
    print(f"Demo videos folder : {DEMO_DIR}")
    print(f"Open in browser    : http://<board-ip>:{port}\n")
    app.run(host="0.0.0.0", port=port, threaded=True)
