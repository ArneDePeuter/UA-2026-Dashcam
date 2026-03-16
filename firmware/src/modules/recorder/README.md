# Video Recorder Module

### VideoPipeline

Owns the GStreamer pipeline and the camera device.

Pipeline layout:

```
v4l2src
   ↓
tee
 ├─ recording branch → encoder → splitmuxsink (rolling chunks)
 └─ detection branch → appsink (low‑rate frames for analysis)
```

### VideoCapturer

Manages the rolling recording buffer.

```
save_event(output_dir)
```
This moves the currently buffered chunks into the specified directory and generates a small manifest file.
This is triggered by IPC of the coordinator process.

### VideoDetector

Consumes frames from the detector branch (`appsink`).
Uses ML to detect car crashes, if a crash it will notify the coordinator process using IPC.
