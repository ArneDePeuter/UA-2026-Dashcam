# IoT Dashcam - Crash Detection System

![dashcam](./docs/image.png)

An end-to-end IoT system that detects car crashes using on-device ML and sensor fusion, then streams crash metadata and video to a cloud backend viewable through a web dashboard.

For a full technical breakdown, look here:
- [docs/architecture.md](docs/architecture.md)
- [docs/paper.pdf](./docs/paper.pdf)
- [docs/presentation.pdf](./docs/presentation.pdf).

## Overview

When a crash occurs, the system:
1. Detects the event via camera (ML inference on the Coral Dev Board) and/or accelerometer threshold
2. Captures a video clip and time-windowed GPS + accelerometer data surrounding the event
3. Uploads everything to the cloud backend
4. Makes it viewable in the web dashboard with video playback, a map, and sensor graphs

## Hardware

| Device | Role |
|---|---|
| **Coral Dev Board** | Runs Edge TPU ML inference on the camera feed to detect crashes |
| **Pytrack** (Pycom) | GPS sensor node — publishes location via MQTT |
| **Pysense** (Pycom) | Accelerometer sensor node — publishes IMU data via MQTT |
| **Edge host** (Linux) | Runs MQTT broker + data consumers + video recorder |

## Repository Structure

```
firmware/
  coral/        # ML inference on the Coral Dev Board (Edge TPU + LSTM)
  edge/         # Docker services: MQTT broker, consumers, video recorder
  pytrack/      # MicroPython GPS firmware (Pycom)
  pysense/      # MicroPython accelerometer firmware (Pycom)
  AP/           # WiFi access point setup for the edge host

ml/             # Jupyter notebook for training the crash detection LSTM

backend/
  device/       # FastAPI backend (async, PostgreSQL, Auth0)

webapp/         # React + TypeScript dashboard (Auth0, Leaflet maps)

infra/
  traefik/      # Reverse proxy config
  postgres/     # DB init SQL

```
