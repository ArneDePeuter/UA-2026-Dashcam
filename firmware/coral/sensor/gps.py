import json
import socket
import threading
from collections import deque
from dataclasses import dataclass
from typing import Deque, List, Optional, Tuple
from datetime import datetime

from core.worker import ThreadWorker


@dataclass
class GpsSample:
    latitude: Optional[float]
    longitude: Optional[float]
    capture_time: datetime


class GpsServer(ThreadWorker):
    def __init__(
        self,
        *,
        host: str = "0.0.0.0",
        port: int = 9001
    ) -> None:
        super().__init__(name="gps-server")

        self._host = host
        self._port = port
        self._server_socket: Optional[socket.socket] = None
        self._client_socket: Optional[socket.socket] = None

        self._buffer: Deque[GpsSample] = deque()
        self._buffer_lock = threading.Lock()

    def get_buffer_snapshot(self) -> List[GpsSample]:
        with self._buffer_lock:
            return list(self._buffer)

    def run(self) -> None:
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((self._host, self._port))
        srv.listen(1)
        srv.settimeout(0.5)

        self._server_socket = srv
        print(f"GpsServer listening on {self._host}:{self._port}")

        try:
            while not self.stopping:
                try:
                    conn, addr = srv.accept()
                except socket.timeout:
                    continue
                except OSError:
                    break

                self._client_socket = conn
                try:
                    self._handle_client(conn, addr)
                finally:
                    self._client_socket = None
        finally:
            try:
                srv.close()
            except OSError:
                pass
            self._server_socket = None

    def stop(self) -> None:
        super().stop()

        if self._client_socket is not None:
            try:
                self._client_socket.close()
            except OSError:
                pass
            self._client_socket = None

        if self._server_socket is not None:
            try:
                self._server_socket.close()
            except OSError:
                pass
            self._server_socket = None

    def _handle_client(self, conn: socket.socket, addr: Tuple[str, int]) -> None:
        client_ip, client_port = addr
        print(f"GpsServer connected: {client_ip}:{client_port}")

        buf = b""

        try:
            with conn:
                conn.settimeout(0.5)

                while not self.stopping:
                    try:
                        data = conn.recv(1024)
                    except socket.timeout:
                        continue

                    if not data:
                        break

                    buf += data

                    while b"\n" in buf:
                        line, buf = buf.split(b"\n", 1)
                        raw = line.decode(errors="ignore").strip()
                        if not raw:
                            continue

                        sample = self._parse_line(raw)
                        print(f"GpsServer received sample: {sample}")
                        with self._buffer_lock:
                            self._buffer.append(sample)

        except Exception as exc:
            print(f"GpsServer client error {client_ip}:{client_port} -> {exc}")
        finally:
            print(f"GpsServer disconnected: {client_ip}:{client_port}")

    def _parse_line(self, raw: str) -> GpsSample:
        payload = json.loads(raw)

        ts_str = payload["ts"]
        data = payload["data"]

        # parse ISO 8601 with Z
        capture_time = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))

        return GpsSample(
            latitude=float(data["lat"]) if data["lat"] is not None else None,
            longitude=float(data["lon"]) if data["lon"] is not None else None,
            capture_time=capture_time,
        )
