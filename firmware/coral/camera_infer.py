import sys
import time
from pathlib import Path

import cv2

from infer import load_model, predict

DEVICE_INDEX = 0


def open_camera(device_index: int) -> cv2.VideoCapture:
    cap = cv2.VideoCapture(device_index)
    if not cap.isOpened():
        return None
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 30)
    return cap


def main():
    device_index = int(sys.argv[1]) if len(sys.argv) > 1 else DEVICE_INDEX

    print(f"Loading model: {Path(__file__).parent / 'crash_classifier_int8_edgetpu.tflite'}")
    interp = load_model()
    print("Model loaded (EdgeTPU)\n")

    cap = open_camera(device_index)
    if cap is None:
        print(f"Failed to open /dev/video{device_index}", file=sys.stderr)
        sys.exit(1)

    print(f"Camera open (/dev/video{device_index}) — running inference (Ctrl+C to stop)\n")

    frame_count = 0
    t_start = time.perf_counter()

    try:
        while True:
            try:
                ok, frame = cap.read()
            except cv2.error:
                continue
            if not ok or frame is None:
                continue

            t0 = time.perf_counter()
            result = predict(interp, frame_bgr=frame)
            elapsed_ms = (time.perf_counter() - t0) * 1000

            frame_count += 1
            total = time.perf_counter() - t_start
            fps = frame_count / total

            label = max(result, key=result.get)
            confidence = result[label]
            print(f"[{frame_count:5d}]  {label:<10}  conf={confidence:.4f}  "
                  f"infer={elapsed_ms:.1f}ms  avg={fps:.1f}fps")

    except KeyboardInterrupt:
        pass
    finally:
        cap.release()
        total = time.perf_counter() - t_start
        if frame_count:
            print(f"\nProcessed {frame_count} frames in {total:.1f}s  "
                  f"({frame_count/total:.1f} fps avg)")


if __name__ == "__main__":
    main()
