# System Architecture

## Components

| Component | Responsibility |
|---|---|
| **Pysense** | Reads accelerometer at 5 Hz, publishes to MQTT |
| **Pytrack** | Reads GPS at 1 Hz, publishes to MQTT |
| **Coral Dev Board** | Runs crash detection ML on camera or demo video, publishes crash events to MQTT |
| **Edge Host** | Hosts the WiFi AP and MQTT broker; keeps rolling buffers of data around crash events; uploads crash metadata to the cloud |
| **Cloud Backend** | Receives uploads from the edge, stores them, serves them to the webapp |
| **Webapp** | Displays crash events with video, GPS map, and accelerometer chart |

## Detailed Docs

- [Firmware](firmware.md) - Pytrack, Pysense, Coral Dev Board, Edge
- [Backend](backend.md) - FastAPI, data model, API reference
- [Webapp](webapp.md) - React app, pages, components
- [ML](ml.md) - model training
