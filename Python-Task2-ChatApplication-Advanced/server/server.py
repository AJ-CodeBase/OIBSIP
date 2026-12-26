import socket
import threading
import sys
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from database.database import (
    register_user,
    login_user,
    save_message,
    create_room,
    join_room,
    get_all_rooms,
    get_message_history
)

from common.protocol import encode_message, receive_message

HOST = "127.0.0.1"
PORT = 5000

clients = []
client_rooms = {}
clients_lock = threading.Lock()


def send_data(client, data):
    client.sendall(encode_message(data))


def broadcast(data, room_id, sender=None):
    with clients_lock:
        recipients = [
            client for client in clients
            if client_rooms.get(client) == room_id
            and client != sender
        ]

    disconnected = []

    for client in recipients:
        try:
            send_data(client, data)
        except OSError:
            disconnected.append(client)

    if disconnected:
        with clients_lock:
            for client in disconnected:
                if client in clients:
                    clients.remove(client)

                client_rooms.pop(client, None)

                try:
                    client.close()
                except OSError:
                    pass


def handle_client(client, address):
    print(f"Connected: {address}")

    buffer = b""
    authenticated_username = None

    try:
        while True:
            message, buffer = receive_message(client, buffer)

            if message is None:
                break

            if not isinstance(message, dict):
                send_data(client, {
                    "type": "error",
                    "message": "Invalid request."
                })
                continue

            message_type = message.get("type")

            if message_type in ("register", "login"):

                if authenticated_username is not None:
                    send_data(client, {
                        "type": "auth_result",
                        "success": False,
                        "message": "Already authenticated."
                    })
                    continue

                username = message.get("username", "").strip()
                password = message.get("password", "")

                if not username or not password:
                    send_data(client, {
                        "type": "auth_result",
                        "success": False,
                        "message": "Username and password are required."
                    })
                    continue

                if len(username) > 30 or len(password) > 128:
                    send_data(client, {
                        "type": "auth_result",
                        "success": False,
                        "message": "Username or password is too long."
                    })
                    continue

                if message_type == "register":
                    success = register_user(username, password)
                    response_message = (
                        "Registration successful!"
                        if success else
                        "Registration failed. Username may already exist."
                    )
                else:
                    success = login_user(username, password)
                    response_message = (
                        "Login successful!"
                        if success else
                        "Invalid username or password."
                    )

                if success:
                    authenticated_username = username

                send_data(client, {
                    "type": "auth_result",
                    "success": success,
                    "message": response_message
                })
                continue

            if authenticated_username is None:
                send_data(client, {
                    "type": "error",
                    "message": "Please login first."
                })
                continue

            if message_type == "create_room":
                room_name = message.get("room_name", "").strip()

                if not room_name:
                    send_data(client, {
                        "type": "room_result",
                        "success": False,
                        "message": "Room name is required."
                    })
                    continue

                if len(room_name) > 40:
                    send_data(client, {
                        "type": "room_result",
                        "success": False,
                        "message": "Room name is too long."
                    })
                    continue

                created = create_room(
                    room_name,
                    authenticated_username
                )

                if not created:
                    send_data(client, {
                        "type": "room_result",
                        "success": False,
                        "message": "Room creation failed. Name may already exist."
                    })
                    continue

                room_id = join_room(
                    room_name,
                    authenticated_username
                )

                if room_id is None:
                    send_data(client, {
                        "type": "room_result",
                        "success": False,
                        "message": "Room was created but could not be joined."
                    })
                    continue

                with clients_lock:
                    client_rooms[client] = room_id

                history = get_message_history(room_id)

                send_data(client, {
                    "type": "room_result",
                    "success": True,
                    "operation": "create",
                    "message": "Room created and joined successfully.",
                    "room_id": room_id,
                    "room_name": room_name,
                    "history": history
                })
                continue

            if message_type == "list_rooms":
                rooms = get_all_rooms()

                send_data(client, {
                    "type": "rooms_list",
                    "rooms": rooms
                })
                continue

            if message_type == "join_room":
                room_name = message.get("room_name", "").strip()

                if not room_name:
                    send_data(client, {
                        "type": "room_result",
                        "success": False,
                        "message": "Room name is required."
                    })
                    continue

                room_id = join_room(
                    room_name,
                    authenticated_username
                )

                if room_id is None:
                    send_data(client, {
                        "type": "room_result",
                        "success": False,
                        "message": "Room not found."
                    })
                    continue

                with clients_lock:
                    client_rooms[client] = room_id

                history = get_message_history(room_id)

                send_data(client, {
                    "type": "room_result",
                    "success": True,
                    "operation": "join",
                    "message": "Joined room successfully.",
                    "room_id": room_id,
                    "room_name": room_name,
                    "history": history
                })
                continue

            if message_type == "message":
                with clients_lock:
                    room_id = client_rooms.get(client)

                if room_id is None:
                    send_data(client, {
                        "type": "error",
                        "message": "Please join a room first."
                    })
                    continue

                chat_message = message.get("message", "").strip()

                if not chat_message:
                    continue

                if len(chat_message) > 2000:
                    send_data(client, {
                        "type": "error",
                        "message": "Message is too long."
                    })
                    continue

                saved = save_message(
                    room_id,
                    authenticated_username,
                    chat_message
                )

                if not saved:
                    send_data(client, {
                        "type": "error",
                        "message": "Message could not be saved."
                    })
                    continue

                broadcast({
                    "type": "message",
                    "username": authenticated_username,
                    "message": chat_message,
                    "room_id": room_id
                }, room_id, sender=client)
                continue

            send_data(client, {
                "type": "error",
                "message": "Unknown request type."
            })

    except (OSError, ValueError, TypeError) as error:
        print(f"Connection error: {address} - {error}")

    finally:
        with clients_lock:
            if client in clients:
                clients.remove(client)

            client_rooms.pop(client, None)

        try:
            client.close()
        except OSError:
            pass

        print(f"Disconnected: {address}")


def start_server():
    server = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    server.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    server.bind((HOST, PORT))
    server.listen()

    print(f"Chat server running on {HOST}:{PORT}")

    try:
        while True:
            client, address = server.accept()

            with clients_lock:
                clients.append(client)

            thread = threading.Thread(
                target=handle_client,
                args=(client, address),
                daemon=True
            )
            thread.start()

    except KeyboardInterrupt:
        print("\nChat server shutting down...")

    finally:
        with clients_lock:
            connected_clients = clients.copy()
            clients.clear()
            client_rooms.clear()

        for client in connected_clients:
            try:
                client.close()
            except OSError:
                pass

        server.close()
        print("Server stopped.")


if __name__ == "__main__":
    start_server()