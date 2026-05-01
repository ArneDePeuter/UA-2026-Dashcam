# ML — Crash Detection

Full training details and results are in [ml/README.md](../ml/README.md). This document gives an architectural overview and explains the design decisions behind the approach.

## Background

The model is inspired by **Chan et al. (2016)** — *Anticipating Accidents in Dashcam Videos* (ACCV 2016) — which proposes a Dynamic-Spatial-Attention RNN (DSA-RNN) for accident anticipation. The DSA-RNN uses Faster R-CNN for object detection, VGG16 for feature extraction, and a recurrent attention mechanism that learns to focus on the objects most likely to be involved in a crash. Training and evaluation is done on the **Car Crash Dataset (CCD)** introduced by Bao et al. (2020) — 1,500 accident videos and 3,000 normal driving videos with per-frame temporal annotations.

We use the same dataset but implement a significantly simplified version of the pipeline, constrained by the hardware available on the Coral Dev Board.

## Why a Diluted Approach

The Coral Edge TPU excels at running small, fully quantised convolutional models (int8) at high throughput. It is not well-suited for recurrent networks like LSTMs — the matrix operations involved do not map efficiently onto the TPU's systolic array, so the LSTM has to run on the Coral's ARM CPU instead. This makes the full DSA-RNN pipeline impractical: VGG16 is too large to quantise well for the TPU, and running a deep attention-based RNN on the CPU would make real-time inference impossible.

In a better hardware setup — a device with a GPU or a more powerful NPU — the full DSA-RNN approach would be significantly more capable. The object-level attention mechanism in particular gives it spatial specificity that our approach lacks: it can identify which vehicle is about to be involved and weight its features accordingly, rather than reasoning from full-frame appearance alone.

## Our Pipeline

We retain the core idea from the paper — temporal modelling over visual features extracted from a sequence of frames — but adapt each stage for the constraints of the Coral:

```
Dashcam frame
      │
      ▼
MobileNetV2 (int8, Edge TPU)   ← finetuned on crash frames (replaces VGG16)
      │  1280-dim feature
      ▼
Concatenate with frame delta   ← motion proxy (2560-dim total)
      │
      ▼
Sliding window (10 frames)
      │
      ▼
LSTM(64) + Dense(1)            ← runs on host CPU in numpy (replaces DSA-RNN)
      │
      ▼
p(crash) > 0.80  →  crash event triggered
```

**MobileNetV2** replaces VGG16 as the feature extractor. It is small enough to quantise to int8 and compile for the Edge TPU, where it runs at ~10.9 ms per frame. We finetuned it on crash and normal frames from the CCD dataset so its feature space is oriented toward crash-relevant visual patterns rather than generic ImageNet categories.

**Frame delta** is concatenated with each feature vector as a cheap motion proxy, borrowing the temporal motion intuition from the paper without needing the IDT (improved dense trajectories) features the paper uses.

**A small LSTM** (64 units) replaces the full attention-based RNN. It is trained on 10-frame sliding windows and runs as a pure NumPy forward pass on the CPU. This adds ~67.7 ms per window — the bottleneck in the pipeline — yielding an end-to-end throughput of ~6 fps on the Coral Dev Board.

## Training

Training follows three phases:

1. **Backbone finetuning** — unfreeze the final 10 layers of MobileNetV2 and finetune on crash / normal frames from CCD
2. **Feature extraction** — run the finetuned backbone over all frames to produce (feature, delta) pairs
3. **LSTM training** — train the temporal classifier on 10-frame sliding windows with balanced class weights

## Results

Evaluated on the CCD test set:

| Metric | Value |
|---|---|
| Crash F1 | 0.70 |
| Crash recall | 0.81 |
| Crash precision | 0.62 |
| Overall accuracy | 0.92 |

The model catches 81% of crash sequences with a ~7% false alarm rate on normal driving footage.

## Model Files

| File | Runs on |
|---|---|
| `firmware/coral/models/feature_extractor_edgetpu.tflite` | Coral Edge TPU |
| `firmware/coral/models/lstm_weights.npz` | Host CPU (NumPy) |
