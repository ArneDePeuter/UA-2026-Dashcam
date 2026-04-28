# Dashcam Crash Detection on Google Coral Edge TPU

A lightweight IoT system for detecting car crashes in dashcam video using a finetuned MobileNetV2 feature extractor accelerated by the Google Coral Edge TPU and a temporal LSTM classifier running on the host CPU.

## Overview

This project implements a real-time crash detection pipeline for embedded edge deployment. Inspired by the Dynamic-Spatial-Attention RNN approach of [Chan et al. (2016)](#references), we propose a simplified architecture optimised for the resource constraints of the Google Coral Dev Board. Rather than the full DSA-RNN pipeline — which requires Faster R-CNN object detection, VGG16 feature extraction, and a recurrent attention mechanism — we replace the feature extraction stage with a crash-finetuned MobileNetV2 backbone that runs natively on the Edge TPU in int8, while retaining the core temporal modelling idea via a lightweight LSTM classifier on the CPU.

The model is trained and evaluated on the **Car Crash Dataset (CCD)** introduced by [Bao et al. (2020)](#references), which provides 1,500 real dashcam accident videos and 3,000 normal driving videos with per-frame temporal annotations.

---

## Pipeline

```
Dashcam frame
      │
      ▼
MobileNetV2 (int8, Edge TPU)   ← finetuned on crash frames
      │  1280-dim feature
      ▼
Concatenate with frame delta   ← motion proxy (2560-dim total)
      │
      ▼
Sliding window (10 frames)
      │
      ▼
LSTM(64) + Dense(1)            ← runs on host CPU in numpy
      │
      ▼
p(crash) > threshold  →  crash event triggered
```

---

## Training Procedure

Training follows a three-phase approach:

### Phase 1 — Backbone Finetuning

MobileNetV2 (pretrained on ImageNet) is finetuned on individual crash and normal frames to learn crash-relevant visual features. Only the final 10 layers are unfrozen. Positive samples are selected from the middle third of each video's crash-labeled frames — the period of clearest visual impact — while negatives are subsampled from normal videos to achieve a 1:2 ratio. This phase achieves a val AUC of 0.999 and near-perfect separation between crash and normal frame probability distributions.

### Phase 2 — Feature Extraction

The finetuned backbone extracts 1280-dim embeddings for every frame. A motion proxy is computed by concatenating each frame's feature vector with the difference from the previous frame, yielding a 2560-dim feature per frame.

### Phase 3 — LSTM Training

A small temporal classifier is trained on sliding windows of 10 consecutive frames (1 second at 10fps). The architecture is:

```
Dense(256, relu) → Dropout(0.3) → LSTM(64, dropout=0.2) → Dropout(0.3) → Dense(1, sigmoid)
```

A sequence is labelled positive if a crash onset falls within the next 10 frames (prediction horizon). To reduce overfitting from highly overlapping windows, sequences are subsampled to at most 3 positive and 5 negative sequences per video. Class imbalance is handled via balanced class weights.

---

## Edge Deployment

The MobileNetV2 feature extractor is converted to TFLite with full int8 quantisation using a representative dataset of 200 training frames, then compiled for the Edge TPU using the `edgetpu_compiler`. The LSTM weights are exported as numpy arrays and run as a pure numpy forward pass on the host CPU, which adds negligible latency (~0.1ms per window).

```
models/
├── feature_extractor_edgetpu.tflite   # runs on Coral Edge TPU
└── lstm_weights.npz                   # runs on CPU in numpy
```

### Running Inference

```bash
python3 lstm_infer.py /path/to/video.mp4
```

The script outputs an annotated video with per-frame crash probability overlaid, and prints timing statistics including Edge TPU and LSTM latency.

---

## Results

Evaluated on the CCD test set (33,078 sequences from 900 videos):

| Metric | Value |
|---|---|
| Crash F1 | 0.70 |
| Crash recall | 0.81 |
| Crash precision | 0.62 |
| Overall accuracy | 0.92 |
| Best threshold | 0.80 |

The model detects 81% of crash sequences with a false alarm rate of approximately 7% on normal driving sequences.

# Dashcam Crash Detection on Google Coral Edge TPU

A lightweight IoT system for detecting car crashes in dashcam video using a finetuned MobileNetV2 feature extractor accelerated by the Google Coral Edge TPU and a temporal LSTM classifier running on the host CPU.

## Overview

This project implements a real-time crash detection pipeline for embedded edge deployment. Inspired by the Dynamic-Spatial-Attention RNN approach of [Chan et al. (2016)](#references), we propose a simplified architecture optimised for the resource constraints of the Google Coral Dev Board. Rather than the full DSA-RNN pipeline — which requires Faster R-CNN object detection, VGG16 feature extraction, and a recurrent attention mechanism — we replace the feature extraction stage with a crash-finetuned MobileNetV2 backbone that runs natively on the Edge TPU in int8, while retaining the core temporal modelling idea via a lightweight LSTM classifier on the CPU.

The model is trained and evaluated on the **Car Crash Dataset (CCD)** introduced by [Bao et al. (2020)](#references), which provides 1,500 real dashcam accident videos and 3,000 normal driving videos with per-frame temporal annotations.

---

## Pipeline

```
Dashcam frame
      │
      ▼
MobileNetV2 (int8, Edge TPU)   ← finetuned on crash frames
      │  1280-dim feature
      ▼
Concatenate with frame delta   ← motion proxy (2560-dim total)
      │
      ▼
Sliding window (10 frames)
      │
      ▼
LSTM(64) + Dense(1)            ← runs on host CPU in numpy
      │
      ▼
p(crash) > threshold  →  crash event triggered
```

---

## Training Procedure

Training follows a three-phase approach:

### Phase 1 — Backbone Finetuning

MobileNetV2 (pretrained on ImageNet) is finetuned on individual crash and normal frames to learn crash-relevant visual features. Only the final 10 layers are unfrozen. Positive samples are selected from the middle third of each video's crash-labeled frames — the period of clearest visual impact — while negatives are subsampled from normal videos to achieve a 1:2 ratio. This phase achieves a val AUC of 0.999 and near-perfect separation between crash and normal frame probability distributions.

### Phase 2 — Feature Extraction

The finetuned backbone extracts 1280-dim embeddings for every frame. A motion proxy is computed by concatenating each frame's feature vector with the difference from the previous frame, yielding a 2560-dim feature per frame.

### Phase 3 — LSTM Training

A small temporal classifier is trained on sliding windows of 10 consecutive frames (1 second at 10fps). The architecture is:

```
Dense(256, relu) → Dropout(0.3) → LSTM(64, dropout=0.2) → Dropout(0.3) → Dense(1, sigmoid)
```

A sequence is labelled positive if a crash onset falls within the next 10 frames (prediction horizon). To reduce overfitting from highly overlapping windows, sequences are subsampled to at most 3 positive and 5 negative sequences per video. Class imbalance is handled via balanced class weights.

---

## Edge Deployment

The MobileNetV2 feature extractor is converted to TFLite with full int8 quantisation using a representative dataset of 200 training frames, then compiled for the Edge TPU using the `edgetpu_compiler`. The LSTM weights are exported as numpy arrays and run as a pure numpy forward pass on the host CPU, which adds negligible latency (~0.1ms per window).

```
models/
├── feature_extractor_edgetpu.tflite   # runs on Coral Edge TPU
└── lstm_weights.npz                   # runs on CPU in numpy
```

### Running Inference

```bash
python3 lstm_infer.py /path/to/video.mp4
```

The script outputs an annotated video with per-frame crash probability overlaid, and prints timing statistics including Edge TPU and LSTM latency.

---

## Results

Evaluated on the CCD test set (33,078 sequences from 900 videos):

| Metric | Value |
|---|---|
| Crash F1 | 0.70 |
| Crash recall | 0.81 |
| Crash precision | 0.62 |
| Overall accuracy | 0.92 |
| Best threshold | 0.80 |

The model detects 81% of crash sequences with a false alarm rate of approximately 7% on normal driving sequences.

### Inference Speed (Google Coral Dev Board)

Tested on a 1280×720 @ 10fps dashcam clip (50 frames):

| Component | Latency |
|---|---|
| MobileNetV2 (Edge TPU) | 10.9ms per frame |
| LSTM + Dense (CPU numpy) | 67.7ms per window |
| End-to-end throughput | 6.0 fps |

The Edge TPU handles feature extraction efficiently at ~92 fps in isolation. The bottleneck is the CPU-side LSTM, which performs a `(10, 2560) × (2560, 256)` matrix projection in numpy on the Coral's ARM CPU — this dominates total latency. End-to-end throughput of 6 fps is below the 10fps input rate, meaning the system processes dashcam footage slightly below real-time on the Coral. For a dashcam event logger this is acceptable since clips can be processed with a short delay, but real-time warning applications would benefit from further optimisation of the projection layer (e.g. quantising the Dense layer or reducing the feature dimension before the LSTM).

---

## Limitations

Using full-frame appearance features rather than object-level crops means the model lacks the spatial specificity that the DSA-RNN attention mechanism provides. Pre-crash frames often look visually similar to normal driving, which is the primary source of false negatives. Future work could incorporate lightweight object detection on the Coral to provide object-level features, moving closer to the full DSA-RNN design.

---

## Dataset

**Car Crash Dataset (CCD)** — Bao et al., ACM Multimedia 2020

- 1,500 trimmed accident videos, 3,000 normal driving videos
- Each video: 50 frames at 10fps
- Per-frame binary temporal annotations
- Environmental attributes: day/night, weather, ego-vehicle involvement

Dataset available at: [https://github.com/Cogito2012/CarCrashDataset](https://github.com/Cogito2012/CarCrashDataset)

---

## References

**Chan et al. (2016)** — Fu-Hsiang Chan, Yu-Ting Chen, Yu Xiang, Min Sun. *Anticipating Accidents in Dashcam Videos.* ACCV 2016.
The primary architectural reference for this project. Proposes the Dynamic-Spatial-Attention RNN for accident anticipation using full-frame and object-level VGG features combined with IDT motion features and a recurrent attention mechanism.

**Bao et al. (2020)** — Wentao Bao, Qi Yu, Yu Kong. *Uncertainty-based Traffic Accident Anticipation with Spatio-Temporal Relational Learning.* ACM Multimedia 2020.
Introduces the Car Crash Dataset (CCD) used for training and evaluation in this project. Proposes a graph convolution and Bayesian RNN approach for accident anticipation.

---

## Hardware

- **Training:** Google Colab (GPU)
- **Inference:** Google Coral Dev Board (Edge TPU + ARM CPU)