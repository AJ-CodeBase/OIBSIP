
import json


def encode_message(data):
    message = json.dumps(data)
    return (message + "\n").encode("utf-8")


def decode_message(data):
    return json.loads(data.decode("utf-8"))


def receive_message(client, buffer):
    while b"\n" not in buffer:
        chunk = client.recv(4096)

        if not chunk:
            return None, buffer

        buffer += chunk

    message, buffer = buffer.split(b"\n", 1)

    if not message:
        return receive_message(client, buffer)

    return decode_message(message), buffer
