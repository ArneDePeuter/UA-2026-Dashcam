from pathlib import Path

import cv2
import numpy as np
import torch

CLASS_NAMES = ["crash", "no_crash"]


def load_model(weights_path: str | Path = "crash_classifier_scripted.pt") -> torch.jit.ScriptModule:
    return torch.jit.load(str(weights_path), map_location="cpu")


def predict(image: str | Path | np.ndarray, model: torch.jit.ScriptModule) -> dict[str, float]:
    """
    image: file path  OR  cv2 frame (H, W, 3) uint8 BGR
    returns: {'crash': 0.97, 'no_crash': 0.03}
    """
    if not isinstance(image, np.ndarray):
        image = cv2.imread(str(image))
    probs = model(torch.from_numpy(image))
    return {cls: round(p.item(), 4) for cls, p in zip(CLASS_NAMES, probs)}


if __name__ == "__main__":
    path = "data/train/crash/frame5_115.jpg"
    path = "image3.png"
    model = load_model()
    result = predict(path, model)
    print(result)
    print("prediction:", max(result, key=result.get))
