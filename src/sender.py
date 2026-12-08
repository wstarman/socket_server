def send_frame(conn, message):
    payload = message.encode("utf-8")
    length = len(payload)

    header = bytearray()
    header.append(0x81)  # FIN=1, Opcode=1 (Text)

    if length <= 125:
        header.append(length)

    elif length <= 65535:
        header.append(126)
        header.extend(length.to_bytes(2, "big"))

    else:
        header.append(127)
        header.extend(length.to_bytes(8, "big"))

    conn.sendall(header + payload)
    print("Sending:", message)
