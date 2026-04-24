from pathlib import Path

import cv2
import matplotlib.pyplot as plt
import numpy as np
import torch

CLASS_NAMES = ["crash", "no_crash"]
N_FRAMES = 5


def load_model(weights_path: str | Path = "crash_classifier_temporal_scripted.pt") -> torch.jit.ScriptModule:
    return torch.jit.load(str(weights_path), map_location="cpu")


def predict(frames: list[np.ndarray | str | Path], model: torch.jit.ScriptModule) -> dict[str, float]:
    """
    frames: list of N cv2 frames (H, W, 3) uint8 BGR, or file paths
    returns: {'crash': 0.97, 'no_crash': 0.03}
    """
    tensors = []
    for f in frames:
        if not isinstance(f, np.ndarray):
            f = cv2.imread(str(f))
        tensors.append(torch.from_numpy(f))
    probs = model(tensors)
    return {cls: round(p.item(), 4) for cls, p in zip(CLASS_NAMES, probs)}


def visualise_clip(clip_dir: str | Path, model: torch.jit.ScriptModule, n_frames: int = N_FRAMES) -> None:
    """Show all frames in a clip bordered red/green by crash classification.

    Slides a window of n_frames across the clip. Each frame is coloured by
    the result of the window that ends at that frame (crash = red, no_crash = green).
    """
    clip_dir = Path(clip_dir)
    frame_paths = sorted(f for f in clip_dir.iterdir() if f.suffix in (".jpg", ".png"))
    total = len(frame_paths)

    # Per-frame label: run window ending at each frame position
    frame_labels = ["no_crash"] * total
    frame_probs  = [0.0] * total

    for i in range(n_frames - 1, total):
        window = frame_paths[i - n_frames + 1 : i + 1]
        result = predict(window, model)
        label  = max(result, key=result.get)
        # propagate crash label backwards through the window
        for j in range(i - n_frames + 1, i + 1):
            if label == "crash" or frame_labels[j] == "no_crash":
                frame_labels[j] = label
                frame_probs[j]  = result[label]

    # Draw 10-column grid
    cols = 10
    rows = (total + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 2, rows * 2.4))
    axes = np.array(axes).flatten()

    for idx, (path, label, prob) in enumerate(zip(frame_paths, frame_labels, frame_probs)):
        ax  = axes[idx]
        img = cv2.cvtColor(cv2.imread(str(path)), cv2.COLOR_BGR2RGB)
        ax.imshow(img)
        ax.set_title(f"#{idx + 1}", fontsize=7)
        ax.axis("off")
        color = "#e74c3c" if label == "crash" else "#2ecc71"
        for spine in ax.spines.values():
            spine.set_edgecolor(color)
            spine.set_linewidth(5)
            spine.set_visible(True)
        ax.text(0.5, -0.1, f"{label}\n{prob:.2f}", transform=ax.transAxes,
                ha="center", fontsize=6, color=color, fontweight="bold")

    for ax in axes[total:]:
        ax.axis("off")

    fig.suptitle(f"{clip_dir.name}  —  red=crash   green=no_crash", fontsize=11)
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    clip_dir = [
        d for d in sorted(Path("data/val").iterdir())
        if d.is_dir() and (d / "labels.csv").exists()][4]
    
    model = load_model()
    print(f"Visualising clip: {clip_dir}")
    visualise_clip(clip_dir, model)
