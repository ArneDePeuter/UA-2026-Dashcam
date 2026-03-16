from pathlib import Path
import threading
from collections import deque
import shutil


class VideoCapturer:
    def __init__(self, rolling_dir: str, buffer_seconds: int, chunk_seconds: int):
        self.rolling_dir = Path(rolling_dir)
        self.rolling_dir.mkdir(parents=True, exist_ok=True)

        self.buffer_seconds = buffer_seconds
        self.chunk_seconds = chunk_seconds
        self.max_chunks = max(1, int(buffer_seconds / chunk_seconds))

        self.lock = threading.Lock()
        self.ring = deque()

    def on_chunk_finalized(self, path: Path):
        with self.lock:
            if path.exists():
                self.ring.append(path)

            while len(self.ring) > self.max_chunks:
                old = self.ring.popleft()
                try:
                    if old.exists():
                        old.unlink()
                except OSError:
                    pass

    def save_event(self, output_dir: str):
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        moved = []
        with self.lock:
            files = list(self.ring)
            self.ring.clear()

        for src in files:
            if not src.exists():
                continue
            dst = output_path / src.name
            try:
                shutil.move(str(src), str(dst))
                moved.append(dst)
            except Exception:
                try:
                    shutil.copy2(str(src), str(dst))
                    moved.append(dst)
                except Exception:
                    pass

        manifest_lines = [
            f"buffer_seconds={self.buffer_seconds}",
            f"chunk_seconds={self.chunk_seconds}",
            f"files={len(moved)}",
            "",
            *[p.name for p in moved],
            "",
        ]
        (output_path / "manifest.txt").write_text(
            "\n".join(manifest_lines),
            encoding="utf-8",
        )

        print(f"[capturer] saved event with {len(moved)} chunks to {output_path}", flush=True)

        return moved

    def clear(self):
        with self.lock:
            self.ring.clear()

        for f in self.rolling_dir.glob("chunk-*.mkv"):
            try:
                f.unlink()
            except OSError:
                pass
