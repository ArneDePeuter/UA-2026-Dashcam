from .pipeline import VideoPipeline
from .capturer import VideoCapturer
from .detector import VideoDetector
from .server import SaveEventServer


def main():
    capturer = VideoCapturer(
        rolling_dir="/tmp/rolling_recorder",
        buffer_seconds=30,
        chunk_seconds=1,
    )

    detector = VideoDetector()

    pipeline = VideoPipeline(
        capturer=capturer,
        detector=detector,
        device="/dev/video0",
        width=640,
        height=480,
        fps=30,
        bitrate_kbps=1000,
        chunk_seconds=1,
    )

    server = SaveEventServer(
        socket_path="/tmp/rolling_recorder.sock",
        capturer=capturer,
    )

    try:
        server.start()
        pipeline.start()
    except KeyboardInterrupt:
        pass
    finally:
        server.stop()
        pipeline.stop()
        capturer.clear()


if __name__ == "__main__":
    main()
