import json
import queue
import socket
import threading
import customtkinter as ctk
from tkinter import messagebox


HOST = "127.0.0.1"
PORT = 5000

COLORS = {
    "background": "#0B0C16",
    "sidebar": "#111322",
    "panel": "#171A2B",
    "panel_light": "#20243A",
    "purple": "#865DFF",
    "blue": "#477BFF",
    "purple_hover": "#7046F5",
    "cyan": "#35D9E8",
    "text": "#F4F3FF",
    "muted": "#9297B4",
    "green": "#49DBA0",
    "border": "#292D46",
}


class ChatApplication(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("NEXUS | Connect Beyond")
        self.geometry("1250x780")
        self.minsize(950, 620)
        self.configure(fg_color=COLORS["background"])

        self.client = None
        self.username = None

        self.running = threading.Event()
        self.responses = queue.Queue()
        self.send_lock = threading.Lock()

        self.rooms = {}
        self.current_room_id = None
        self.room_buttons = {}
        self.pending_room_name = None

        self.show_login()
        self.after(20, self.process_queue)
        self.protocol("WM_DELETE_WINDOW", self.close_application)

    # ---------------- NETWORK ----------------

    def connect_server(self):
        if self.client and self.running.is_set():
            return True

        if self.client:
            try:
                self.client.close()
            except OSError:
                pass
            self.client = None

        try:
            client = socket.socket(
                socket.AF_INET,
                socket.SOCK_STREAM
            )
            client.connect((HOST, PORT))

            self.client = client
            self.running.set()

            receiver = threading.Thread(
                target=self.receive_messages,
                args=(client,),
                daemon=True
            )
            receiver.start()

            return True

        except OSError as error:
            self.running.clear()

            if self.client:
                try:
                    self.client.close()
                except OSError:
                    pass

            self.client = None

            messagebox.showerror(
                "Connection Error",
                f"Could not connect to server.\n\n{error}"
            )
            return False

    def send_data(self, data):
        if not self.client or not self.running.is_set():
            messagebox.showerror(
                "Connection Error",
                "You are not connected to the server."
            )
            return False

        try:
            encoded = (
                json.dumps(data) + "\n"
            ).encode("utf-8")

            with self.send_lock:
                self.client.sendall(encoded)

            return True

        except OSError:
            self.running.clear()

            messagebox.showerror(
                "Connection Error",
                "Connection to server was lost."
            )
            return False

    def receive_messages(self, client):
        buffer = b""

        try:
            while self.running.is_set():
                chunk = client.recv(4096)

                if not chunk:
                    break

                buffer += chunk

                while b"\n" in buffer:
                    raw_message, buffer = buffer.split(b"\n", 1)

                    if not raw_message:
                        continue

                    message = json.loads(
                        raw_message.decode("utf-8")
                    )

                    if isinstance(message, dict):
                        self.responses.put(message)

        except (OSError, ValueError, json.JSONDecodeError):
            pass

        finally:
            self.running.clear()
            self.responses.put({
                "type": "connection_closed"
            })

    def process_queue(self):
        try:
            while True:
                message = self.responses.get_nowait()
                message_type = message.get("type")

                if message_type == "auth_result":
                    self.handle_auth_result(message)

                elif message_type == "rooms_list":
                    self.handle_rooms(message)

                elif message_type == "room_result":
                    self.handle_room_result(message)

                elif message_type == "message":
                    self.handle_incoming_message(message)

                elif message_type == "error":
                    self.show_system_message(
                        message.get("message", "Server error.")
                    )

                elif message_type == "connection_closed":
                    if self.winfo_exists():
                        if hasattr(self, "messages_frame"):
                            self.show_system_message(
                                "Server connection closed."
                            )

                        if hasattr(self, "auth_button"):
                            self.auth_button.configure(
                                state="normal",
                                text="LOGIN  →"
                            )

        except queue.Empty:
            pass

        if self.winfo_exists():
            self.after(20, self.process_queue)

    # ---------------- LOGIN SCREEN ----------------

    def show_login(self):
        self.clear_window()

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        background = ctk.CTkFrame(
            self,
            fg_color=COLORS["background"]
        )
        background.grid(row=0, column=0, sticky="nsew")

        card = ctk.CTkFrame(
            background,
            width=430,
            fg_color=COLORS["panel"],
            corner_radius=22,
            border_width=1,
            border_color=COLORS["border"]
        )
        card.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            card,
            text="N",
            width=65,
            height=65,
            corner_radius=18,
            fg_color=COLORS["purple"],
            font=("Arial", 32, "bold"),
            text_color="white"
        ).pack(pady=(35, 12))

        ctk.CTkLabel(
            card,
            text="NEXUS CHAT",
            font=("Arial", 27, "bold"),
            text_color=COLORS["text"]
        ).pack()

        ctk.CTkLabel(
            card,
            text="CONNECT BEYOND",
            font=("Arial", 10, "bold"),
            text_color=COLORS["cyan"]
        ).pack(pady=(4, 25))

        self.auth_mode = ctk.StringVar(value="Login")

        ctk.CTkSegmentedButton(
            card,
            values=["Login", "Register"],
            variable=self.auth_mode,
            selected_color=COLORS["purple"],
            selected_hover_color=COLORS["purple_hover"],
            fg_color=COLORS["panel_light"],
            command=self.update_auth_title
        ).pack(fill="x", padx=35, pady=(0, 22))

        self.auth_title = ctk.CTkLabel(
            card,
            text="Welcome back",
            font=("Arial", 20, "bold"),
            text_color=COLORS["text"]
        )
        self.auth_title.pack(pady=(0, 15))

        self.username_input = ctk.CTkEntry(
            card,
            width=340,
            height=48,
            placeholder_text="Username",
            corner_radius=10,
            fg_color=COLORS["panel_light"],
            border_color=COLORS["border"]
        )
        self.username_input.pack(padx=35, pady=7)

        self.password_input = ctk.CTkEntry(
            card,
            width=340,
            height=48,
            placeholder_text="Password",
            show="*",
            corner_radius=10,
            fg_color=COLORS["panel_light"],
            border_color=COLORS["border"]
        )
        self.password_input.pack(padx=35, pady=7)

        self.auth_button = ctk.CTkButton(
            card,
            text="LOGIN  →",
            height=48,
            corner_radius=11,
            fg_color=COLORS["purple"],
            hover_color=COLORS["purple_hover"],
            font=("Arial", 13, "bold"),
            command=self.authenticate
        )
        self.auth_button.pack(
            fill="x",
            padx=35,
            pady=(20, 30)
        )

    def update_auth_title(self, value):
        if value == "Login":
            self.auth_title.configure(text="Welcome back")
            self.auth_button.configure(text="LOGIN  →")
        else:
            self.auth_title.configure(text="Create your account")
            self.auth_button.configure(text="CREATE ACCOUNT  →")

    def authenticate(self):
        username = self.username_input.get().strip()
        password = self.password_input.get()

        if not username or not password:
            messagebox.showwarning(
                "Required",
                "Enter username and password."
            )
            return

        if len(username) > 30 or len(password) > 128:
            messagebox.showwarning(
                "Invalid",
                "Username or password is too long."
            )
            return

        if not self.connect_server():
            return

        self.username = username

        request = {
            "type": (
                "login"
                if self.auth_mode.get() == "Login"
                else "register"
            ),
            "username": username,
            "password": password
        }

        if self.send_data(request):
            self.auth_button.configure(
                state="disabled",
                text="CONNECTING..."
            )

    def handle_auth_result(self, message):
        self.auth_button.configure(state="normal")

        if not message.get("success"):
            messagebox.showwarning(
                "Authentication",
                message.get("message", "Authentication failed.")
            )
            return

        self.show_chat()
        self.request_rooms()

    # ---------------- CHAT INTERFACE ----------------

    def show_chat(self):
        self.clear_window()

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(
            self,
            width=260,
            fg_color=COLORS["sidebar"],
            corner_radius=0
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        ctk.CTkLabel(
            self.sidebar,
            text="◈  NEXUS",
            font=("Arial", 25, "bold"),
            text_color=COLORS["text"]
        ).pack(anchor="w", padx=23, pady=(32, 5))

        ctk.CTkLabel(
            self.sidebar,
            text="CONNECT BEYOND",
            font=("Arial", 10, "bold"),
            text_color=COLORS["cyan"]
        ).pack(anchor="w", padx=27, pady=(0, 35))

        ctk.CTkLabel(
            self.sidebar,
            text="YOUR CHANNELS",
            font=("Arial", 10, "bold"),
            text_color=COLORS["muted"]
        ).pack(anchor="w", padx=22, pady=8)

        self.rooms_frame = ctk.CTkFrame(
            self.sidebar,
            fg_color="transparent"
        )
        self.rooms_frame.pack(fill="x", padx=13, pady=8)

        ctk.CTkButton(
            self.sidebar,
            text="+  Create a channel",
            height=42,
            fg_color=COLORS["panel"],
            hover_color=COLORS["panel_light"],
            text_color=COLORS["cyan"],
            command=self.create_room
        ).pack(fill="x", padx=15, pady=12)

        profile = ctk.CTkFrame(
            self.sidebar,
            fg_color=COLORS["panel"],
            corner_radius=12
        )
        profile.pack(
            side="bottom",
            fill="x",
            padx=14,
            pady=20
        )

        ctk.CTkLabel(
            profile,
            text=self.username[0].upper(),
            width=40,
            height=40,
            corner_radius=12,
            fg_color=COLORS["purple"],
            font=("Arial", 16, "bold")
        ).pack(side="left", padx=10, pady=10)

        ctk.CTkLabel(
            profile,
            text=self.username + "\n● Online",
            justify="left",
            font=("Arial", 12),
            text_color=COLORS["text"]
        ).pack(side="left")

        self.main = ctk.CTkFrame(
            self,
            fg_color=COLORS["background"],
            corner_radius=0
        )
        self.main.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=22,
            pady=20
        )

        self.main.grid_columnconfigure(0, weight=1)
        self.main.grid_rowconfigure(1, weight=1)

        self.header = ctk.CTkFrame(
            self.main,
            fg_color=COLORS["panel"],
            corner_radius=14,
            height=80
        )
        self.header.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 15)
        )
        self.header.grid_propagate(False)

        self.room_title = ctk.CTkLabel(
            self.header,
            text="#  Select a room",
            font=("Arial", 21, "bold"),
            text_color=COLORS["text"]
        )
        self.room_title.pack(side="left", padx=20, pady=20)

        ctk.CTkLabel(
            self.header,
            text="● CONNECTED",
            font=("Arial", 10, "bold"),
            text_color=COLORS["green"]
        ).pack(side="right", padx=20)

        self.messages_frame = ctk.CTkScrollableFrame(
            self.main,
            fg_color=COLORS["panel"],
            corner_radius=14
        )
        self.messages_frame.grid(
            row=1,
            column=0,
            sticky="nsew",
            pady=(0, 15)
        )

        self.composer = ctk.CTkFrame(
            self.main,
            fg_color=COLORS["panel"],
            corner_radius=13
        )
        self.composer.grid(row=2, column=0, sticky="ew")
        self.composer.grid_columnconfigure(0, weight=1)

        self.message_input = ctk.CTkEntry(
            self.composer,
            placeholder_text="Write a message...",
            height=48,
            border_width=0,
            fg_color="transparent",
            font=("Arial", 13)
        )
        self.message_input.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=15,
            pady=7
        )
        self.message_input.bind("<Return>", self.send_message)

        ctk.CTkButton(
            self.composer,
            text="➤",
            width=48,
            height=42,
            corner_radius=11,
            fg_color=COLORS["purple"],
            hover_color=COLORS["purple_hover"],
            font=("Arial", 18, "bold"),
            command=self.send_message
        ).grid(row=0, column=1, padx=10)

    # ---------------- ROOMS ----------------

    def request_rooms(self):
        self.send_data({"type": "list_rooms"})

    def handle_rooms(self, message):
        self.rooms = {}

        for room_id, room_name in message.get("rooms", []):
            self.rooms[room_id] = room_name

        for widget in self.rooms_frame.winfo_children():
            widget.destroy()

        self.room_buttons = {}

        for room_id, room_name in self.rooms.items():
            button = ctk.CTkButton(
                self.rooms_frame,
                text=f"#   {room_name}",
                anchor="w",
                height=40,
                corner_radius=9,
                fg_color=(
                    "#30264F"
                    if room_id == self.current_room_id
                    else COLORS["panel"]
                ),
                hover_color=COLORS["panel_light"],
                text_color=(
                    COLORS["cyan"]
                    if room_id == self.current_room_id
                    else COLORS["text"]
                ),
                command=lambda rid=room_id: self.join_room(rid)
            )
            button.pack(fill="x", pady=3)
            self.room_buttons[room_id] = button

    def create_room(self):
        dialog = ctk.CTkInputDialog(
            text="Enter new room name:",
            title="Create Channel"
        )
        room_name = dialog.get_input()

        if not room_name or not room_name.strip():
            return

        room_name = room_name.strip()

        if len(room_name) > 40:
            messagebox.showwarning(
                "Room name",
                "Room name cannot exceed 40 characters."
            )
            return

        if any(
            existing_name.casefold() == room_name.casefold()
            for existing_name in self.rooms.values()
        ):
            messagebox.showwarning(
                "Room already exists",
                "A room with this name already exists. Select it from the channel list."
            )
            return

        self.pending_room_name = room_name

        if not self.send_data({
            "type": "create_room",
            "room_name": room_name
        }):
            self.pending_room_name = None

    def join_room(self, room_id):
        room_name = self.rooms.get(room_id)

        if not room_name:
            return

        self.pending_room_name = None

        self.send_data({
            "type": "join_room",
            "room_name": room_name
        })

    def handle_room_result(self, message):
        if not message.get("success"):
            self.pending_room_name = None

            messagebox.showwarning(
                "Room",
                message.get("message", "Room operation failed.")
            )
            return

        room_id = message.get("room_id")

        if room_id is None:
            self.pending_room_name = None
            messagebox.showwarning(
                "Room",
                "The server did not return a room ID."
            )
            return

        operation = message.get("operation", "join")

        if operation == "create" and self.pending_room_name:
            room_name = self.pending_room_name
        else:
            room_name = message.get("room_name")

        self.pending_room_name = None

        if not room_name:
            room_name = self.rooms.get(room_id, f"Room {room_id}")

        self.rooms[room_id] = room_name
        self.current_room_id = room_id

        self.room_title.configure(
            text=f"#  {room_name}"
        )

        for widget in self.messages_frame.winfo_children():
            widget.destroy()

        for username, message_text, timestamp in message.get("history", []):
            self.add_message(
                username,
                message_text,
                timestamp
            )

        for rid, button in self.room_buttons.items():
            button.configure(
                fg_color=(
                    "#30264F"
                    if rid == room_id
                    else COLORS["panel"]
                ),
                text_color=(
                    COLORS["cyan"]
                    if rid == room_id
                    else COLORS["text"]
                )
            )

        self.messages_frame.after(100, self.scroll_messages)

        if message.get("message"):
            self.show_system_message(message.get("message"))

        self.request_rooms()

    # ---------------- MESSAGING ----------------

    def send_message(self, event=None):
        if self.current_room_id is None:
            messagebox.showinfo(
                "Select Room",
                "Please join a room first."
            )
            return

        message_text = self.message_input.get().strip()

        if not message_text:
            return

        if len(message_text) > 2000:
            messagebox.showwarning(
                "Message",
                "Message cannot exceed 2000 characters."
            )
            return

        if self.send_data({
            "type": "message",
            "message": message_text
        }):
            self.add_message(
                self.username,
                message_text,
                "You"
            )
            self.message_input.delete(0, "end")

    def handle_incoming_message(self, message):
        incoming_room_id = message.get("room_id")

        if incoming_room_id is None:
            return

        if incoming_room_id != self.current_room_id:
            return

        self.add_message(
            message.get("username", "Unknown"),
            message.get("message", ""),
            "Now"
        )

    def add_message(self, username, message_text, timestamp):
        row = ctk.CTkFrame(
            self.messages_frame,
            fg_color="transparent"
        )
        row.pack(fill="x", padx=15, pady=8)

        own = username == self.username

        avatar = ctk.CTkLabel(
            row,
            text=username[0].upper() if username else "?",
            width=38,
            height=38,
            corner_radius=12,
            fg_color=(
                COLORS["purple"]
                if own else COLORS["blue"]
            ),
            font=("Arial", 14, "bold")
        )
        avatar.pack(side="left", anchor="n", padx=(0, 10))

        content = ctk.CTkFrame(
            row,
            fg_color="transparent"
        )
        content.pack(side="left", fill="x", expand=True)

        top = ctk.CTkFrame(
            content,
            fg_color="transparent"
        )
        top.pack(fill="x")

        ctk.CTkLabel(
            top,
            text=username,
            font=("Arial", 12, "bold"),
            text_color=(
                COLORS["cyan"]
                if own else COLORS["text"]
            )
        ).pack(side="left")

        ctk.CTkLabel(
            top,
            text=timestamp,
            font=("Arial", 10),
            text_color=COLORS["muted"]
        ).pack(side="left", padx=10)

        bubble = ctk.CTkFrame(
            content,
            fg_color=(
                "#30264F"
                if own else COLORS["panel_light"]
            ),
            corner_radius=12
        )
        bubble.pack(anchor="w", pady=(5, 0))

        ctk.CTkLabel(
            bubble,
            text=message_text,
            font=("Arial", 13),
            text_color=COLORS["text"],
            wraplength=650,
            justify="left"
        ).pack(padx=13, pady=10)

        self.messages_frame.after(100, self.scroll_messages)

    def show_system_message(self, text):
        if not hasattr(self, "messages_frame"):
            return

        ctk.CTkLabel(
            self.messages_frame,
            text=text,
            font=("Arial", 11),
            text_color=COLORS["cyan"]
        ).pack(pady=8)

    def scroll_messages(self):
        try:
            self.messages_frame._parent_canvas.yview_moveto(1.0)
        except (AttributeError, RuntimeError):
            pass

    # ---------------- UTILITIES ----------------

    def clear_window(self):
        for widget in self.winfo_children():
            widget.destroy()

    def close_application(self):
        self.running.clear()

        if self.client:
            try:
                self.client.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

            try:
                self.client.close()
            except OSError:
                pass

            self.client = None

        self.destroy()


if __name__ == "__main__":
    app = ChatApplication()
    app.mainloop()