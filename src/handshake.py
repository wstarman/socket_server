import hashlib
import base64


def handshake(conn):
    request = b""

    while b"\r\n\r\n" not in request:
        chunk = conn.recv(1024)

        if not chunk:
            return False

        request += chunk

    headers = request.decode("utf-8").split("\r\n")

    key = None

    for header in headers:
        if header.lower().startswith("sec-websocket-key:"):
            key = header.split(":", 1)[1].strip()
            break

    if key is None:
        return False

    GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

    accept = base64.b64encode(
        hashlib.sha1((key + GUID).encode()).digest()
    ).decode()

    response = (
        "HTTP/1.1 101 Switching Protocols\r\n"
        "Upgrade: websocket\r\n"
        "Connection: Upgrade\r\n"
        f"Sec-WebSocket-Accept: {accept}\r\n"
        "\r\n"
    )

    conn.sendall(response.encode())
    return True
