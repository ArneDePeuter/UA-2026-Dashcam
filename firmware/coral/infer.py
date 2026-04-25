import sys
import time
from pathlib import Path
from typing import Union

import cv2
import numpy as np
from pycoral.utils.edgetpu import make_interpreter

MODEL_PATH = Path(__file__).parent / "crash_classifier_int8_edgetpu.tflite"
CLASS_NAMES = ["crash", "no_crash"]
IMG_SIZE = 224


def _preprocess(img_bgr: np.ndarray) -> np.ndarray:
    img = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    img = cv2.resize(img, (IMG_SIZE, IMG_SIZE))
    img = img.astype(np.float32) / 127.5 - 1.0
    return img[np.newaxis]


def _quantize(arr: np.ndarray, details: dict) -> np.ndarray:
    dtype = details["dtype"]
    if dtype == np.float32:
        return arr
    scale, zero_point = details["quantization"]
    if dtype == np.uint8:
        return np.clip(np.round(arr / scale + zero_point), 0, 255).astype(np.uint8)
    return np.clip(np.round(arr / scale + zero_point), -128, 127).astype(np.int8)


def _dequantize(arr: np.ndarray, details: dict) -> np.ndarray:
    if details["dtype"] == np.float32:
        return arr
    scale, zero_point = details["quantization"]
    return (arr.astype(np.float32) - zero_point) * scale


def load_model(model_path: Path = MODEL_PATH):
    interp = make_interpreter(str(model_path))
    interp.allocate_tensors()
    return interp


def predict(interp, image_path: Union[str, Path, None] = None, frame_bgr: np.ndarray = None) -> dict:
    if frame_bgr is not None:
        img = frame_bgr
    else:
        img = cv2.imread(str(image_path))
        if img is None:
            raise FileNotFoundError(f"Could not read image: {image_path}")

    inp = _preprocess(img)
    input_details = interp.get_input_details()
    output_details = interp.get_output_details()

    interp.set_tensor(input_details[0]["index"], _quantize(inp, input_details[0]))
    interp.invoke()

    raw_out = interp.get_tensor(output_details[0]["index"])
    logits = _dequantize(raw_out, output_details[0])[0]

    # model output already has softmax applied
    return {cls: round(float(p), 4) for cls, p in zip(CLASS_NAMES, logits)}


def main():
    args = sys.argv[1:]

    video_dir = Path(__file__).parent / "video"
    if args:
        images = [Path(a) for a in args]
    elif video_dir.is_dir():
        images = sorted(video_dir.glob("*.jpg")) + sorted(video_dir.glob("*.png"))
    else:
        images = []

    print(f"Loading model: {MODEL_PATH}")
    interp = load_model()
    print(f"Model loaded (EdgeTPU)\n")

    print(f"Processing {len(images)} image(s) from {video_dir if not args else 'args'}\n")

    t_start = time.perf_counter()
    for i, path in enumerate(images, 1):
        t0 = time.perf_counter()
        result = predict(interp, image_path=path)
        elapsed = time.perf_counter() - t0

        label = max(result, key=result.get)
        print(f"[{i}/{len(images)}] {path.name}  →  {label}  ({elapsed*1000:.1f} ms)")

    total = time.perf_counter() - t_start
    if images:
        fps = len(images) / total
        print(f"\nDone: {len(images)} images in {total:.2f}s  ({fps:.1f} img/s)")


if __name__ == "__main__":
    main()
