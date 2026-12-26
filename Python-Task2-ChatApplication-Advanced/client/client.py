import socket
import threading
import getpass
import sys
import os
import queue

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from common.protocol import encode_message, receive_message

HOST = "127.0.0.1"
PORT = 5000

send_lock = threading.Lock()


def send_data(client, data):
    with send_lock:
        client.sendall(encode_message(data))


def receive_messages(client, responses, running):
    buffer = b""

    try:
        while running.is_set():
            message, buffer = receive_message(client, buffer)

            if message is None:
                break

            if not isinstance(message, dict):
                continue

            if message.get("type") == "message":
                print(
                    f"\n[{message.get('room_id')}] "
                    f"{message.get('username')}: "
                    f"{message.get('message')}"
                )
            else:
                responses.put(message)

    except (OSError, ValueError, TypeError):
        pass

    finally:
        running.clear()
        responses.put(None)
        print("\nServer connection closed.")


def receive_response(responses):
    response = responses.get()

    if response is None:
        raise ConnectionError("Server disconnected.")

    return response


def authenticate(client, responses):
    while True:
        print("\n===== ACCOUNT =====")
        print("1. Register")
        print("2. Login")
        print("3. Exit")

        choice = input("Choose option: ").strip()

        if choice == "3":
            return None

        if choice not in ("1", "2"):
            print("Invalid option.")
            continue

        username = input("Username: ").strip()
        password = getpass.getpass("Password: ")

        if not username or not password:
            print("Fields cannot be empty.")
            continue

        send_data(client, {
            "type": "register" if choice == "1" else "login",
            "username": username,
            "password": password
        })

        response = receive_response(responses)
        print("\n" + response.get("message", ""))

        if response.get("success"):
            return username


def room_menu(client, responses):
    while True:
        print("\n===== CHAT ROOMS =====")
        print("1. Create Room")
        print("2. List Rooms")
        print("3. Join Room")
        print("4. Logout / Exit")

        choice = input("Choose option: ").strip()

        if choice == "4":
            return None

        if choice == "1":
            room_name = input("Enter new room name: ").strip()

            if not room_name:
                print("Room name cannot be empty.")
                continue

            send_data(client, {
                "type": "create_room",
                "room_name": room_name
            })

            response = receive_response(responses)
            print(response.get("message", ""))

            if response.get("success"):
                return response.get("room_id")

        elif choice == "2":
            send_data(client, {"type": "list_rooms"})
            response = receive_response(responses)

            rooms = response.get("rooms", [])
            print("\nAvailable Rooms:")

            if not rooms:
                print("No rooms available.")
            else:
                for room_id, room_name in rooms:
                    print(f"{room_id}. {room_name}")

        elif choice == "3":
            room_name = input("Enter room name: ").strip()

            if not room_name:
                print("Room name cannot be empty.")
                continue

            send_data(client, {
                "type": "join_room",
                "room_name": room_name
            })

            response = receive_response(responses)
            print(response.get("message", ""))

            if response.get("success"):
                print("\n===== MESSAGE HISTORY =====")

                for username, message, timestamp in response.get("history", []):
                    print(f"[{timestamp}] {username}: {message}")

                return response.get("room_id")

        else:
            print("Invalid option.")


def chat_room(client, room_id, running):
    print(f"\n===== ENTERED ROOM {room_id} =====")
    print("Type 'exit' to leave this room.")

    while running.is_set():
        try:
            message = input("You: ").strip()

            if message.lower() == "exit":
                break

            if not message:
                continue

            send_data(client, {
                "type": "message",
                "message": message
            })

            print(f"You: {message}")

        except (OSError, EOFError):
            running.clear()
            break


def connect_to_server():
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    try:
        client.connect((HOST, PORT))
        print("Connected to chat server!")
        return client

    except OSError:
        print("Could not connect to server.")
        client.close()
        return None


def start_client():
    client = connect_to_server()

    if client is None:
        return

    running = threading.Event()
    running.set()
    responses = queue.Queue()

    receiver = threading.Thread(
        target=receive_messages,
        args=(client, responses, running),
        daemon=True
    )
    receiver.start()

    try:
        username = authenticate(client, responses)

        if username is None:
            return

        print(f"\nWelcome, {username}!")

        while running.is_set():
            room_id = room_menu(client, responses)

            if room_id is None:
                break

            chat_room(client, room_id, running)

    except (OSError, ValueError, ConnectionError, EOFError) as error:
        print("Connection ended:", error)

    finally:
        running.clear()

        try:
            client.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

        client.close()
        print("Client closed.")


if __name__ == "__main__":
    start_client()