def recv_exact(conn, size):
    data = b""

    while len(data) < size:
        chunk = conn.recv(size - len(data))

        if not chunk:
            raise ConnectionError("Client disconnected")

        data += chunk

    return data


def recv_frame(conn):
    header = recv_exact(conn, 2)

    byte1, byte2 = header

    fin = (byte1 >> 7) & 1
    opcode = byte1 & 0x0F

    masked = (byte2 >> 7) & 1
    length = byte2 & 0x7F

    if length == 126:
        length = int.from_bytes(recv_exact(conn, 2), "big")

    elif length == 127:
        length = int.from_bytes(recv_exact(conn, 8), "big")

    if masked:
        mask = recv_exact(conn, 4)
    else:
        mask = None

    payload = recv_exact(conn, length)

    if masked:
        payload = bytes(
            b ^ mask[i % 4]
            for i, b in enumerate(payload)
        )

    return fin, opcode, payload
