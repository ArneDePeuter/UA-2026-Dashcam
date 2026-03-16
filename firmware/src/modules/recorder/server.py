import os
import socket
import threading
from pathlib import Path


class SaveEventServer:
    def __init__(self, socket_path: str, capturer):
        self.socket_path = Path(socket_path)
        self.capturer = capturer

        self.running = False
        self.server_socket = None
        self.server_thread = None

    def _handle_client(self, conn: socket.socket):
        try:
            raw = b""
            while True:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                raw += chunk

            try:
                output_dir = raw.decode("utf-8").strip()
            except UnicodeDecodeError:
                output_dir = ""

            if not output_dir:
                conn.sendall(b"ERR output_dir is required\n")
                return

            output_path = Path(output_dir)
            if not output_path.is_absolute():
                conn.sendall(b"ERR output_dir must be absolute\n")
                return

            try:
                self.capturer.save_event(str(output_path))
                conn.sendall(b"OK\n")
            except Exception as exc:
                conn.sendall(f"ERR {exc}\n".encode("utf-8"))

        finally:
            try:
                conn.close()
            except Exception:
                pass

    def _serve(self):
        try:
            if self.socket_path.exists():
                self.socket_path.unlink()

            self.server_socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            self.server_socket.bind(str(self.socket_path))
            self.server_socket.listen(8)
            os.chmod(str(self.socket_path), 0o666)

            while self.running:
                try:
                    conn, _ = self.server_socket.accept()
                except OSError:
                    break

                threading.Thread(
                    target=self._handle_client,
                    args=(conn,),
                    daemon=True,
                ).start()

        finally:
            if self.server_socket is not None:
                try:
                    self.server_socket.close()
                except Exception:
                    pass
                self.server_socket = None

            try:
                if self.socket_path.exists():
                    self.socket_path.unlink()
            except OSError:
                pass

    def start(self):
        if self.running:
            return

        self.running = True
        self.server_thread = threading.Thread(target=self._serve, daemon=True)
        self.server_thread.start()

    def stop(self):
        self.running = False

        if self.server_socket is not None:
            try:
                self.server_socket.close()
            except Exception:
                pass

        try:
            if self.socket_path.exists():
                self.socket_path.unlink()
        except OSError:
            pass
