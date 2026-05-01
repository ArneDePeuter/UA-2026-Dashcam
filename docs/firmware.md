# Firmware

## Network

All sensing devices connect to the WiFi AP broadcast by the edge host:

- **SSID**: `DashcamAP`
- **Edge host IP**: `10.42.0.1`
- **MQTT broker**: `10.42.0.1:1883`

The AP has an internet uplink, which is how devices reach `pool.ntp.org` for time sync and how the edge host uploads data to the cloud backend. In a real-world deployment this uplink would typically be a mobile data connection — either a smartphone acting as a hotspot or a dedicated SIM card in the edge device.

---

## Pycom Sensor Nodes

Both nodes run MicroPython on Pycom hardware. On boot they:
1. Connect to `DashcamAP`
2. Sync time to `pool.ntp.org`
3. Connect to the MQTT broker at `10.42.0.1:1883`
4. Enter a publish loop; on MQTT failure they disconnect, wait 2 s, and retry once before giving up on that sample

### Pysense (`firmware/pysense/`)

Reads the LIS2HH12 3-axis accelerometer via the Pycoproc shield.

- **MQTT topic**: `sample/acceleration`
- **Rate**: 5 Hz (200 ms delay)
- **Payload**:
  ```json
  { "timestamp": <ms>, "ax": <g>, "ay": <g>, "az": <g> }
  ```

### Pytrack (`firmware/pytrack/`)

Reads the L76GNSS GPS module via the Pycoproc shield.

- **MQTT topic**: `sample/gps`
- **Rate**: 1 Hz
- **Payload**:
  ```json
  { "timestamp": <ms>, "latitude": <deg>, "longitude": <deg> }
  ```

---

## Edge (`firmware/edge/`)

Runs as a Docker Compose stack. Provides the WiFi AP to sensors and the Coral board, and handles all data collection and upload. Each consumer can be independently configured with a pre- and post-crash window size, so you can control exactly how much context is captured around each event.

### MQTT

Eclipse Mosquitto 2 broker — the central message bus for all local pub/sub traffic between the sensor nodes, the Coral board, and the consumer services.

### Acceleration Consumer

Buffers incoming accelerometer samples in memory and listens for `events/crash`. When a crash event arrives it uploads the buffered window (configurable seconds before and after the event) to the backend.

Accelerometer samples are published by the Pysense at **QoS 0** (fire-and-forget). At 5 Hz the volume of messages is high, and losing an occasional sample is acceptable — adding acknowledgement overhead for every reading would waste bandwidth and slow the sensor loop.

The consumer also performs its own crash detection independent of the Coral board: when the magnitude of the acceleration vector (2-norm of ax, ay, az) exceeds a configurable threshold (default 2.5 G), it publishes its own `events/crash` at **QoS 1**. This ensures the event is delivered at least once and is not silently dropped. The threshold captures the rapid deceleration that occurs during a collision, providing a hardware-level safety net if the ML inference is unavailable.

### GPS Consumer

Buffers GPS samples and captures the same configurable window around each crash event for upload.

GPS samples are published by the Pytrack at **QoS 0** for the same reason as accelerometer data — the position updates steadily at 1 Hz and losing a single point has negligible impact on the resulting track.

### Video Recorder

Records from `/dev/video0` at 1280×720 @ 30 fps and cuts a clip around each crash event for upload.

The video recorder is intentionally kept separate from the Coral Dev Board's camera. This separation serves two purposes. First, it allows multiple cameras to be added independently — you could run several video recorder containers pointing at different devices to capture multiple angles without any changes to the ML pipeline. Second, it keeps the Coral inference as fast as possible: maintaining rolling video buffers in memory is CPU- and memory-intensive and would compete with the TPU workload.

There is also a hardware reason: the Coral Dev Board's camera outputs raw YUV frames, a format optimised for ML inference on the Edge TPU but not suitable for efficient storage or streaming. A standard webcam attached to the edge host outputs MJPEG — compressed frames that can be assembled into a video clip far more efficiently.

### Crash Consumer

Listens for `events/crash` and forwards each event to the backend. This records the crash reason (the label from the ML model, or `"accelerometer_threshold"` from the acceleration consumer), which the webapp displays alongside the video and sensor data.

### Resilient Uploader (`resilient_uploader.py`)

All consumers use a shared upload library instead of posting directly to the backend. On any failure — whether a network error or a non-201 response — the payload is serialised to a JSON file inside a persistent Docker volume (`/data/upload_queue`). A background `retry_loop` wakes every 60 seconds, scans the queue, and retries each item, removing it from disk only on success. Video clip files that have already been deleted are dropped from the queue rather than retried forever.

This means no crash event, sensor window, or video clip is lost during temporary connectivity outages.

---

## Coral Dev Board (`firmware/coral/`)

Connected to `DashcamAP` and synced to `pool.ntp.org`. Runs a two-stage crash detection pipeline:

1. **Feature extractor** — MobileNet compiled for the Edge TPU (`feature_extractor_edgetpu.tflite`). Extracts a feature vector from each frame at hardware speed.
2. **LSTM classifier** — pure NumPy LSTM (`lstm_weights.npz`) operating on a rolling window of 10 consecutive feature vectors. Fires when confidence exceeds 0.80.

On detection it publishes to `events/crash`:
```json
{ "crash_id": "coral-ml-<timestamp_ms>", "timestamp": <ms>, "reason": "<label>" }
```

A 30-second cooldown prevents duplicate events.

### Demo (`demo_server.py`)

Starts a Flask web server on port 5000. Because a real car environment is not always available for testing, this mode lets you pick any `.mp4` from `demo_videos/` through the browser UI. The exact same Edge TPU + LSTM pipeline runs on the video frames instead of a live camera, and real MQTT events are published to the broker (toggle-able from the UI). The browser shows a live MJPEG stream of the processed video with a confidence graph overlaid so you can see the model firing in real time. This lets the full stack be exercised end-to-end without a physical camera or car.
