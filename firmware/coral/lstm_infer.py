#!/usr/bin/env python3
"""
Crash anticipation inference for Coral Dev Board.
Uses Edge TPU for feature extraction, optimized numpy LSTM for prediction.
"""

import cv2
import time
import numpy as np
import collections
from pathlib import Path
from tflite_runtime.interpreter import Interpreter, load_delegate

# ── Configuration ──────────────────────────────────────────────────────────
TFLITE_PATH  = "./models/feature_extractor_edgetpu.tflite"
WEIGHTS_PATH = "./models/lstm_weights.npz"

WINDOW_SIZE  = 10
IMG_SIZE     = (224, 224)
CRASH_THRESH = 0.80

# ── Numpy LSTM implementation ──────────────────────────────────────────────
def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -500, 500)))

def relu(x):
    return np.maximum(0, x)

class NumpyLSTM:
    def __init__(self, W, U, b):
        self.W = W
        self.U = U
        self.b = b
        self.hidden_size = W.shape[1] // 4

    def forward(self, x, return_sequences=False):
        n  = self.hidden_size
        h  = np.zeros(n, dtype=np.float32)
        c  = np.zeros(n, dtype=np.float32)
        hs = []

        # Precompute all input projections outside loop
        X = x @ self.W + self.b  # (T, 4n)

        for t in range(len(x)):
            gates = X[t] + h @ self.U
            i = sigmoid(gates[0*n:1*n])
            f = sigmoid(gates[1*n:2*n])
            g = np.tanh( gates[2*n:3*n])
            o = sigmoid(gates[3*n:4*n])
            c = f * c + i * g
            h = o * np.tanh(c)
            if return_sequences:
                hs.append(h.copy())

        return np.array(hs) if return_sequences else h

class NumpyCrashDetector:
    def __init__(self, weights_path):
        w = np.load(weights_path, allow_pickle=False)

        keys       = list(w.keys())
        lstm_keys  = sorted([k for k in keys if 'lstm' in k.lower()])
        dense_keys = sorted([k for k in keys if 'dense' in k.lower()])

        print("LSTM keys:", lstm_keys)
        print("Dense keys:", dense_keys)

        # Dense projection: Dense(256, relu)
        self.W_proj = w[dense_keys[0]]  # (2560, 256)
        self.b_proj = w[dense_keys[1]]  # (256,)

        # Single LSTM(64)
        self.lstm = NumpyLSTM(
            W=w[lstm_keys[0]],   # (256, 256) — input kernel
            U=w[lstm_keys[1]],   # (64, 256)  — recurrent kernel
            b=w[lstm_keys[2]]    # (256,)      — bias
        )

        # Output Dense(1, sigmoid)
        self.W_out = w[dense_keys[2]]  # (64, 1)
        self.b_out = w[dense_keys[3]]  # (1,)

    def predict(self, x):
        # x shape: (10, 2560)
        # project each timestep down to 256
        x_proj = relu(x @ self.W_proj + self.b_proj)  # (10, 256)
        # run LSTM over projected sequence
        h = self.lstm.forward(x_proj, return_sequences=False)  # (64,)
        # output sigmoid
        out = sigmoid(h @ self.W_out + self.b_out)  # (1,)
        return float(out[0])

# ── Model loading ──────────────────────────────────────────────────────────
def load_models(tflite_path=TFLITE_PATH, weights_path=WEIGHTS_PATH):
    ext = Interpreter(
        model_path=str(tflite_path),
        experimental_delegates=[load_delegate('libedgetpu.so.1')]
    )
    ext.allocate_tensors()
    ext_in  = ext.get_input_details()[0]['index']
    ext_out = ext.get_output_details()[0]['index']
    det = NumpyCrashDetector(str(weights_path))
    return ext, ext_in, ext_out, det

# ── Feature extraction ─────────────────────────────────────────────────────
def extract_feature(ext, ext_in, ext_out, frame_bgr):
    rgb     = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    resized = cv2.resize(rgb, IMG_SIZE).astype(np.uint8)
    ext.set_tensor(ext_in, np.expand_dims(resized, axis=0))
    ext.invoke()
    return ext.get_tensor(ext_out)[0].astype(np.float32)

# ── Main ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    VIDEO_PATH   = sys.argv[1] if len(sys.argv) > 1 else "./demo_videos/crash_001112.mp4"
    OUTPUT_VIDEO = "output_annotated.mp4"

    print("Loading models...")
    extractor, ext_in, ext_out, detector = load_models()
    print(f"  Feature extractor ready")
    print(f"  LSTM ready")

    cap    = cv2.VideoCapture(VIDEO_PATH)
    fps    = cap.get(cv2.CAP_PROP_FPS)
    width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total  = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    print(f"\nVideo: {width}x{height} @ {fps:.1f}fps, {total} frames")

    out = cv2.VideoWriter(OUTPUT_VIDEO,
                          cv2.VideoWriter_fourcc(*'mp4v'),
                          fps, (width, height))

    feature_buffer = collections.deque(maxlen=WINDOW_SIZE)
    prev_feature   = None
    frame_count    = 0
    probs          = []
    t_start        = time.time()

    # Timing breakdown
    t_ext  = 0.0
    t_lstm = 0.0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        t0           = time.time()
        feat         = extract_feature(extractor, ext_in, ext_out, frame)
        t_ext       += time.time() - t0

        delta        = np.zeros_like(feat) if prev_feature is None \
                       else feat - prev_feature
        prev_feature = feat.copy()
        feature_buffer.append(np.concatenate([feat, delta]))
        frame_count += 1

        prob = 0.0
        if len(feature_buffer) == WINDOW_SIZE:
            t0     = time.time()
            prob   = detector.predict(np.array(feature_buffer, dtype=np.float32))
            t_lstm += time.time() - t0

        probs.append(prob)

        color = (0, 0, 255) if prob >= CRASH_THRESH else (0, 255, 0)
        label = f"CRASH {prob:.2f}" if prob >= CRASH_THRESH else f"OK {prob:.2f}"
        cv2.rectangle(frame, (0, 0), (260, 65), (0, 0, 0), -1)
        cv2.putText(frame, label, (10, 45),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, 2)
        bar_w = int(prob * 200)
        cv2.rectangle(frame, (10, 52), (210, 62), (50, 50, 50), -1)
        cv2.rectangle(frame, (10, 52), (10 + bar_w, 62), color, -1)

        out.write(frame)
        print(f"Frame {frame_count:4d}/{total} | prob={prob:.3f}", end='\r')

    cap.release()
    out.release()

    elapsed = time.time() - t_start
    n_lstm  = max(1, frame_count - WINDOW_SIZE + 1)
    print(f"\n\nDone in {elapsed:.1f}s ({frame_count/elapsed:.1f} fps)")
    print(f"Edge TPU avg : {t_ext/frame_count*1000:.1f}ms")
    print(f"LSTM avg     : {t_lstm/n_lstm*1000:.1f}ms")
    print(f"Output       : {OUTPUT_VIDEO}")
    print(f"Max prob     : {max(probs):.3f}")
    print(f"Above thresh : {sum(p >= CRASH_THRESH for p in probs)}/{total}")