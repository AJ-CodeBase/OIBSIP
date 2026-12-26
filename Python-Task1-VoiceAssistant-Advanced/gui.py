
import customtkinter as ctk
import threading
import textwrap

from main import (
    process_message,
    listen,
    speak,
    stop_speaking,
    set_muted,
    conversation_history
)

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

root = ctk.CTk()
root.title("NEXUS AI | Advanced Voice Assistant")
root.geometry("1250x800")
root.minsize(950, 650)
root.configure(fg_color="#0B0D12")

root.grid_columnconfigure(1, weight=1)
root.grid_rowconfigure(0, weight=1)

voice_stop_event = None
voice_request = False
message_row = 1

sidebar = ctk.CTkFrame(root, width=230, corner_radius=0, fg_color="#11141B")
sidebar.grid(row=0, column=0, sticky="nsew")
sidebar.grid_propagate(False)

ctk.CTkLabel(sidebar, text="◈  NEXUS AI", font=("Segoe UI", 24, "bold"), text_color="#E8EDF7").pack(pady=(35, 5), padx=20, anchor="w")
ctk.CTkLabel(sidebar, text="ADVANCED VOICE ASSISTANT", font=("Segoe UI", 9), text_color="#737D91").pack(padx=23, anchor="w")
ctk.CTkFrame(sidebar, height=1, fg_color="#252B38").pack(fill="x", padx=18, pady=30)
ctk.CTkLabel(sidebar, text="WORKSPACE", font=("Segoe UI", 10, "bold"), text_color="#68758B").pack(padx=22, anchor="w", pady=(0, 12))

new_chat_button = ctk.CTkButton(sidebar, text="＋   New Conversation", anchor="w", height=44, corner_radius=9, fg_color="transparent", hover_color="#202735", text_color="#C4CDDC", font=("Segoe UI", 12), command=lambda: new_conversation())
new_chat_button.pack(fill="x", padx=12, pady=4)

clear_button = ctk.CTkButton(sidebar, text="⌫   Clear Chat", anchor="w", height=44, corner_radius=9, fg_color="transparent", hover_color="#202735", text_color="#C4CDDC", font=("Segoe UI", 12), command=lambda: clear_chat())
clear_button.pack(fill="x", padx=12, pady=4)

ctk.CTkLabel(sidebar, text="SYSTEM STATUS", font=("Segoe UI", 10, "bold"), text_color="#68758B").pack(side="bottom", padx=22, pady=(0, 12), anchor="w")
ctk.CTkLabel(sidebar, text="● Interface ready", font=("Segoe UI", 11), text_color="#55C99A").pack(side="bottom", padx=22, pady=(0, 30), anchor="w")

main_area = ctk.CTkFrame(root, corner_radius=0, fg_color="#0B0D12")
main_area.grid(row=0, column=1, sticky="nsew")
main_area.grid_columnconfigure(0, weight=1)
main_area.grid_rowconfigure(1, weight=1)

header = ctk.CTkFrame(main_area, height=75, corner_radius=0, fg_color="#11141B")
header.grid(row=0, column=0, sticky="ew")
header.grid_propagate(False)

ctk.CTkLabel(header, text="Assistant Dashboard", font=("Segoe UI", 19, "bold"), text_color="#E8EDF7").pack(side="left", padx=25, pady=22)

status_label = ctk.CTkLabel(header, text="● Ready", font=("Segoe UI", 11), text_color="#55C99A")
status_label.pack(side="right", padx=15)

def set_status(message, color="#55C99A"):
    status_label.configure(text=f"● {message}", text_color=color)

chat_area = ctk.CTkScrollableFrame(main_area, fg_color="#0B0D12", corner_radius=0)
chat_area.grid(row=1, column=0, sticky="nsew", padx=22, pady=15)
chat_area.grid_columnconfigure(0, weight=1)
chat_area.grid_columnconfigure(1, weight=1)

def update_scroll():
    try:
        chat_area.update_idletasks()
        chat_area._parent_canvas.yview_moveto(1.0)
    except Exception:
        pass

def show_welcome():
    global message_row

    welcome = ctk.CTkFrame(chat_area, fg_color="transparent")
    welcome.grid(row=0, column=0, columnspan=2, pady=100)

    ctk.CTkLabel(welcome, text="◈", font=("Segoe UI", 55), text_color="#8CA9FF").pack(pady=10)
    ctk.CTkLabel(welcome, text="How can I help you today?", font=("Segoe UI", 27, "bold"), text_color="#E8EDF7").pack(pady=8)
    ctk.CTkLabel(welcome, text="Ask a question or start a conversation with your AI assistant.", font=("Segoe UI", 12), text_color="#7E899D").pack()

    message_row = 1

def add_message(message, sender):
    global message_row

    if message_row == 1:
        for widget in chat_area.winfo_children():
            if widget.grid_info().get("row") == 0:
                widget.destroy()

    chat_area.update_idletasks()

    available_width = max(320, chat_area.winfo_width() - 80)
    bubble_width = min(680, available_width)
    text_width = bubble_width - 40

    message_text = str(message)
    chars_per_line = max(25, int(text_width / 8))
    wrapped_lines = 0

    for line in message_text.splitlines():
        if not line:
            wrapped_lines += 1
        else:
            wrapped_lines += max(1, len(textwrap.wrap(line, width=chars_per_line)))

    text_height = min(500, max(45, wrapped_lines * 21 + 20))

    bubble = ctk.CTkFrame(chat_area, width=bubble_width, corner_radius=14, fg_color="#202A3A" if sender == "You" else "#171C26")
    column = 1 if sender == "You" else 0

    bubble.grid(row=message_row, column=column, sticky="e" if sender == "You" else "w", padx=12, pady=9)
    bubble.grid_columnconfigure(0, weight=1)

    ctk.CTkLabel(bubble, text=sender, font=("Segoe UI", 10, "bold"), text_color="#8CA9FF" if sender == "You" else "#55C99A").pack(anchor="w", padx=15, pady=(11, 3))

    message_box = ctk.CTkTextbox(bubble, width=text_width, height=text_height, wrap="word", font=("Segoe UI", 13), text_color="#E8EDF7", fg_color="transparent", border_width=0, corner_radius=0, activate_scrollbars=True)
    message_box.pack(fill="x", padx=15, pady=(2, 12))
    message_box.insert("1.0", message_text)
    message_box.configure(state="disabled")

    message_row += 1
    root.after(150, update_scroll)

def clear_chat():
    global message_row

    for widget in chat_area.winfo_children():
        widget.destroy()

    message_row = 1
    show_welcome()
    set_status("Ready")

def new_conversation():
    conversation_history.clear()
    clear_chat()

show_welcome()

input_area = ctk.CTkFrame(main_area, fg_color="#11141B", corner_radius=15)
input_area.grid(row=2, column=0, sticky="ew", padx=22, pady=17)
input_area.grid_columnconfigure(0, weight=1)

message_input = ctk.CTkEntry(input_area, placeholder_text="Message your AI assistant...", height=48, font=("Segoe UI", 13), fg_color="#202632", border_width=0, text_color="#FFFFFF", placeholder_text_color="#788397", corner_radius=10)
message_input.grid(row=0, column=0, sticky="ew", padx=(15, 8), pady=14)

def finish_voice_response():
    set_status("Ready")
    send_button.configure(state="normal")
    mic_button.configure(state="normal")

def speak_response(answer):
    try:
        speak(answer)
    finally:
        root.after(0, finish_voice_response)

def display_ai_response(answer, voice_response=False):
    add_message(answer, "Assistant")

    if voice_response:
        set_status("Speaking...", "#8CA9FF")
        threading.Thread(target=speak_response, args=(answer,), daemon=True).start()
    else:
        set_status("Ready")
        send_button.configure(state="normal")
        mic_button.configure(state="normal")

def get_ai_response(message, voice_response=False):
    try:
        answer = process_message(message)
        root.after(0, display_ai_response, answer, voice_response)
    except Exception as error:
        print("AI Error:", error)
        root.after(0, display_ai_response, f"Sorry, something went wrong: {error}", False)

def send_message():
    global voice_request

    message = message_input.get().strip()

    if not message:
        return

    should_speak = voice_request
    voice_request = False

    add_message(message, "You")
    message_input.delete(0, "end")

    send_button.configure(state="disabled")
    mic_button.configure(state="disabled")
    set_status("Thinking...", "#E8B65A")

    threading.Thread(target=get_ai_response, args=(message, should_speak), daemon=True).start()

def handle_voice_input(voice_text, cancelled=False):
    global voice_request

    if cancelled:
        voice_request = False
        set_status("Listening stopped")

    elif voice_text:
        voice_request = True
        message_input.delete(0, "end")
        message_input.insert(0, voice_text)
        message_input.focus()
        set_status("Speech captured — press Send")

    else:
        voice_request = False
        set_status("Speech not recognized — try again", "#E8B65A")

    send_button.configure(state="normal")
    mic_button.configure(state="normal")
    stop_listening_button.configure(state="disabled")

def get_voice_input(stop_event):
    try:
        voice_text = listen(stop_event=stop_event, timeout=15, phrase_time_limit=10)
        cancelled = stop_event.is_set()

        root.after(0, handle_voice_input, voice_text, cancelled)

    except Exception as error:
        print("Microphone Error:", error)
        root.after(0, handle_voice_input, None, False)

def microphone_clicked():
    global voice_stop_event

    voice_stop_event = threading.Event()

    send_button.configure(state="disabled")
    mic_button.configure(state="disabled")
    stop_listening_button.configure(state="normal")

    set_status("Listening...", "#E8B65A")

    threading.Thread(target=get_voice_input, args=(voice_stop_event,), daemon=True).start()

def stop_listening_clicked():
    if voice_stop_event is not None:
        voice_stop_event.set()

    stop_listening_button.configure(state="disabled")
    set_status("Stopping microphone...", "#E8B65A")

def stop_speaking_clicked():
    stop_speaking()
    finish_voice_response()

def toggle_mute():
    mute_button.muted = not mute_button.muted
    set_muted(mute_button.muted)
    mute_button.configure(text="Unmute" if mute_button.muted else "Mute")

stop_listening_button = ctk.CTkButton(header, text="■ Stop Listening", width=115, height=32, fg_color="#A33B45", hover_color="#812D36", state="disabled", command=stop_listening_clicked)
stop_listening_button.pack(side="right", padx=5)

stop_button = ctk.CTkButton(header, text="■ Stop Voice", width=100, height=32, fg_color="#343D50", hover_color="#45516A", command=stop_speaking_clicked)
stop_button.pack(side="right", padx=5)

mute_button = ctk.CTkButton(header, text="Mute", width=70, height=32, command=toggle_mute)
mute_button.muted = False
mute_button.pack(side="right", padx=5)

mic_button = ctk.CTkButton(input_area, text="🎙", width=48, height=43, corner_radius=10, fg_color="#252D3C", hover_color="#354158", command=microphone_clicked)
mic_button.grid(row=0, column=1, padx=5, pady=14)

send_button = ctk.CTkButton(input_area, text="Send", width=85, height=43, corner_radius=10, fg_color="#8CA9FF", hover_color="#708FEA", text_color="#101522", font=("Segoe UI", 12, "bold"), command=send_message)
send_button.grid(row=0, column=2, padx=(5, 12), pady=14)

message_input.bind("<Return>", lambda event: send_message())

def on_closing():
    if voice_stop_event is not None:
        voice_stop_event.set()

    stop_speaking()
    root.destroy()

root.protocol("WM_DELETE_WINDOW", on_closing)
root.mainloop()
