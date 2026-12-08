import socket
import threading
import hashlib
import base64

from sender import *
from decoder import *
from handshake import *

HOST = "0.0.0.0"
PORT = 8765

clients = set()
clients_lock = threading.Lock()


def broadcast(sender, message):
    with clients_lock:
        targets = list(clients)
    for client in targets:
        if client is sender:
            continue
        try:
            send_frame(client, message)
        except OSError:
            remove_client(client)
            print("OSERROR!")


def remove_client(conn):
    with clients_lock:
        clients.discard(conn)
    try:
        conn.close()
    except OSError:
        pass


def handle_client(conn, addr):
    try:
        if not handshake(conn):
            return
        with clients_lock:
            clients.add(conn)
        print(f"WebSocket connected: {addr}")
        while True:
            fin, opcode, payload = recv_frame(conn)

            if opcode == 0x8:  # Close
                break

            elif opcode == 0x9:  # Ping
                send_control_frame(conn, 0xA, payload)
                continue

            elif opcode == 0x1:  # Text
                message = payload.decode("utf-8")
                print(f"from {addr}: {message}")
                broadcast(conn, message)
    except (ConnectionError, OSError, UnicodeDecodeError):
        pass
    finally:
        remove_client(conn)
        print(f"Disconnected: {addr}")


def send_control_frame(conn, opcode, payload):
    if len(payload) > 125:
        raise ValueError("Control frame too large")

    conn.sendall(bytes([0x80 | opcode, len(payload)]) + payload)


server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind((HOST, PORT))
server.listen()

print(f"WebSocket Server listening on port {PORT}")

while True:
    conn, addr = server.accept()

    threading.Thread(
        target=handle_client,
        args=(conn, addr),
        daemon=True
    ).start()
