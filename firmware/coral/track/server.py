import socket
import threading

HOST = "0.0.0.0"
PORT = 9000

def handle_client(conn, addr):
    print("Connected:", addr)
    buf = b""
    try:
        with conn:
            while True:
                data = conn.recv(1024)
                if not data:
                    break
                buf += data
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    print("RX from {}:{} -> {}".format(addr[0], addr[1], line.decode(errors="ignore")))
    except Exception as e:
        print("Client error from {}:{} -> {}".format(addr[0], addr[1], e))
    finally:
        print("Disconnected:", addr)

srv = socket.socket()
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind((HOST, PORT))
srv.listen(5)

print("Listening on", PORT)

while True:
    conn, addr = srv.accept()
    t = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
    t.start()
