
import socket
import time
import ujson


class DataHandler:
    def handle(self, data: dict) -> bool:
        raise NotImplementedError


class SocketDataHandler(DataHandler):
    def __init__(self, ip: str, port: int) -> None:
        self.ip = ip
        self.port = port
        self.sock = None

    def connect_socket(self):
        s = None
        try:
            s = socket.socket()
            s.connect((self.ip, self.port))
            return s
        except Exception:
            if s is not None:
                try:
                    s.close()
                except Exception:
                    pass
            return None
    
    def handle(self, data: dict) -> None:
        if self.sock is None:
            self.sock = self.connect_socket()

        line = ujson.dumps(data) + '\n'

        try:
            self.sock.send(line.encode())
        except Exception:
            try:
                self.sock.close()
            except:
                pass
            self.sock = None
            return False
        return True


class PrintDataHandler(DataHandler):
    def handle(self, data: dict) -> bool:
        print(data)
        return True
