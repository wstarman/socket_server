import socket
import threading
import json

from src.sender import *
from src.decoder import *
from src.handshake import *

HOST = "0.0.0.0"
PORT = 8765

clients: dict[str, socket.socket] = {}
clients_lock = threading.Lock()

game_server_conn = None
game_server_addr = None


def broadcast(sender, target_addrs, message):
    with clients_lock:
        targets = [
            clients[addr]
            for addr in target_addrs
            if addr in clients and clients[addr] != sender
        ]

    for target in targets:
        try:
            send_frame(target, message)
        except OSError:
            remove_client(target)
            print("OSERROR!")


def remove_client(conn):
    global game_server_conn, game_server_addr

    with clients_lock:
        remove_addrs = [
            addr for addr, client in clients.items()
            if client == conn
        ]

        for addr in remove_addrs:
            del clients[addr]

            if addr == game_server_addr:
                game_server_conn = None
                game_server_addr = None

    try:
        conn.close()
    except OSError:
        pass


def handle_client(conn, addr):
    global game_server_conn, game_server_addr

    try:
        if not handshake(conn):
            return

        with clients_lock:
            clients[addr] = conn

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
                print(f"Received from {addr}: {message}")

                if message == "!Register Server":
                    with clients_lock:
                        game_server_conn = conn
                        game_server_addr = addr

                    print(f"Game server registered: {addr}")

                elif conn == game_server_conn:  # server to clients
                    parsed_msg: dict = json.loads(message)
                    broadcast(
                        conn,
                        parsed_msg["to"],
                        json.dumps(parsed_msg["message"])
                    )

                else:  # client to server
                    if game_server_addr is not None:
                        json_msg = json.dumps(
                            {
                                "message": json.loads(message),
                                "from": addr
                            },
                            ensure_ascii=False
                        )
                        send_frame(game_server_conn, json_msg)
                    else:
                        print("Game server is not registered!")

    except (ConnectionError, OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError) as e:
        print(f"Client error {addr}: {e}")

    finally:
        json_msg = json.dumps(
            {
                "message": {"event": "disconnect"},
                "from": addr
            },
            ensure_ascii=False
        )
        send_frame(game_server_conn, json_msg)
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
    addr = f"{addr[0]}:{addr[1]}"
    threading.Thread(
        target=handle_client,
        args=(conn, addr),
        daemon=True
    ).start()
