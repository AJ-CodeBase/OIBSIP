# NEXUS AI – Advanced Voice Assistant

## Project Overview
NEXUS AI is an advanced Python-based AI voice assistant that combines conversational AI, speech recognition, text-to-speech, and web search capabilities in a modern graphical interface.

## Objective
The objective of this project is to develop an intelligent assistant that can understand user queries through text or voice and provide helpful responses.

## Features
- AI-powered conversational responses using Google Gemini.
- Voice input through microphone.
- Text-to-speech responses.
- Text-based chat interface.
- Web search integration using Tavily.
- Weather information using Open-Meteo.
- Website opening functionality.
- Mute and unmute voice responses.
- Stop speaking and stop listening controls.
- Conversation history.
- Modern CustomTkinter graphical interface.
- Long-response display with scrolling support.

## Technologies Used
- Python
- CustomTkinter
- SpeechRecognition
- PyAudioWPatch
- pyttsx3
- Google Gemini API
- Tavily Search API
- Open-Meteo API
- Requests
- Threading

## Project Structure
```text
Python-Task1-VoiceAssistant-Advanced/
│
├── main.py
├── gui.py
├── config.py
├── requirements.txt
├── .env
└── README.md
```

## Installation
1. Install Python.
2. Open the project directory in a terminal.
3. Install the required dependencies:

```bash
pip install -r requirements.txt
```

4. Configure the required API credentials in the environment configuration.

## How to Run
Run the following command:

```bash
python gui.py
```

## How It Works
1. The user enters a question through text or microphone.
2. SpeechRecognition converts spoken input into text.
3. The application processes the query using its AI and utility functions.
4. Google Gemini generates conversational responses.
5. pyttsx3 converts responses into speech when voice interaction is used.
6. The GUI displays the response.

## Learning Outcomes
- Working with Python libraries and APIs.
- Integrating conversational AI into an application.
- Implementing speech recognition and text-to-speech.
- Building graphical interfaces with CustomTkinter.
- Using threading for responsive GUI operations.
- Handling API requests and exceptions.

## Author
**Abdullah Jafar**

## Internship
Python Programming Internship – Oasis Infobyte

## Screenshots

### Main Interface
![NEXUS AI Main Interface](screenshots/NEXUS_AI_Screenshot_1.png)

### AI Chat
![NEXUS AI Chat](screenshots/NEXUS_AI_Screenshot_2.png)