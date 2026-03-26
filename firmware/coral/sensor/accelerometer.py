import json
import socket
import threading
from collections import deque
from dataclasses import dataclass
from datetime import datetime
from typing import Deque, List, Optional, Tuple

from core.worker import ThreadWorker


@dataclass
class AccelerationSample:
    ax: Optional[float]
    ay: Optional[float]
    az: Optional[float]
    capture_time: datetime


class AccelerometerServer(ThreadWorker):
    def __init__(
        self,
        *,
        host: str = "0.0.0.0",
        port: int = 9000,
    ) -> None:
        super().__init__(name="accelerometer-server")

        self._host = host
        self._port = port
        self._server_socket: Optional[socket.socket] = None
        self._client_socket: Optional[socket.socket] = None

        self._buffer: Deque[AccelerationSample] = deque()
        self._buffer_lock = threading.Lock()

    def get_buffer_snapshot(self) -> List[AccelerationSample]:
        with self._buffer_lock:
            return list(self._buffer)

    def run(self) -> None:
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((self._host, self._port))
        srv.listen(1)
        srv.settimeout(0.5)

        self._server_socket = srv
        print(f"AccelerometerServer listening on {self._host}:{self._port}")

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
        print(f"AccelerometerServer connected: {client_ip}:{client_port}")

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
                        print(f"AccelerometerServer received sample: {sample}")
                        with self._buffer_lock:
                            self._buffer.append(sample)

        except Exception as exc:
            print(f"AccelerometerServer client error {client_ip}:{client_port} -> {exc}")
        finally:
            print(f"AccelerometerServer disconnected: {client_ip}:{client_port}")

    def _parse_line(self, raw: str) -> AccelerationSample:
        payload = json.loads(raw)

        ts_str = payload["ts"]
        data = payload["data"]

        capture_time = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))

        return AccelerationSample(
            ax=float(data["ax"]) if data["ax"] is not None else None,
            ay=float(data["ay"]) if data["ay"] is not None else None,
            az=float(data["az"]) if data["az"] is not None else None,
            capture_time=capture_time,
        )
