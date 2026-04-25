from pathlib import Path

import cv2
import numpy as np
import torch
import tensorflow as tf

CLASS_NAMES = ["crash", "no_crash"]

MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD  = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def _preprocess(img_bgr: np.ndarray) -> np.ndarray:
    img = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    img = cv2.resize(img, (256, 256))
    img = img[16:240, 16:240].astype(np.float32) / 255.0
    img = (img - MEAN) / STD
    return img[np.newaxis]


def load_tflite_model(model_path: str | Path = "crash_classifier_int8.tflite"):
    model_path = str(model_path)
    interp = tf.lite.Interpreter(model_path=model_path)
    interp.allocate_tensors()
    return interp


def _quantize(arr: np.ndarray, details: dict) -> np.ndarray:
    """Cast float32 tensor to the dtype the interpreter expects, applying quant params if INT8."""
    dtype = details['dtype']
    if dtype == np.float32:
        return arr
    scale, zero_point = details['quantization']
    arr = np.clip(np.round(arr / scale + zero_point), -128, 127).astype(np.int8)
    return arr


def _dequantize(arr: np.ndarray, details: dict) -> np.ndarray:
    """Cast INT8 output back to float32 if needed."""
    if details['dtype'] == np.float32:
        return arr
    scale, zero_point = details['quantization']
    return (arr.astype(np.float32) - zero_point) * scale


def predict_tflite(image: str | Path | np.ndarray, interp) -> dict[str, float]:
    if not isinstance(image, np.ndarray):
        image = cv2.imread(str(image))

    inp = _preprocess(image)

    input_details  = interp.get_input_details()
    output_details = interp.get_output_details()

    interp.set_tensor(input_details[0]['index'], _quantize(inp, input_details[0]))
    interp.invoke()

    logits = _dequantize(interp.get_tensor(output_details[0]['index']), output_details[0])[0]
    exp = np.exp(logits - logits.max())
    probs = exp / exp.sum()
    return {cls: round(float(p), 4) for cls, p in zip(CLASS_NAMES, probs)}


if __name__ == "__main__":
    path = ".\\\data\\val\\crash\\frame5_314.jpg"
    interp = load_tflite_model()
    print(predict_tflite(path, interp))
