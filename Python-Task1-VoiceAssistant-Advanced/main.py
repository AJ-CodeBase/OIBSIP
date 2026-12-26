
import sys
import json
import re
import time
import threading
import requests
import speech_recognition as sr
import pyaudiowpatch
import webbrowser
import pyttsx3

sys.modules["pyaudio"] = pyaudiowpatch

from config import client, tavily_api_key


SYSTEM_INSTRUCTIONS = """
You are an intelligent desktop voice assistant.
Understand natural language and answer clearly and accurately.
Keep spoken responses short and simple.
Be polite and professional.
Never pretend that you performed an action you did not perform.
"""


conversation_history = []

speech_muted = False
speech_engine = None
speech_lock = threading.Lock()

recognizer = sr.Recognizer()
recognizer.energy_threshold = 300
recognizer.dynamic_energy_threshold = True
recognizer.pause_threshold = 1.5


class GeminiServiceError(Exception):
    pass


def is_exit_command(user_text):
    text = user_text.lower().strip()
    text = re.sub(r"[^\w\s]", "", text)

    patterns = [
        r"^(please\s+)?(exit|quit|goodbye|good bye)$",
        r"^(please\s+)?(stop|close|shut down)\s+(the\s+)?assistant$",
        r"^(i said|i mean)\s+(exit|quit|goodbye)$"
    ]

    return any(re.fullmatch(pattern, text) for pattern in patterns)


def generate_gemini_response(contents, config=None):
    for attempt in range(3):
        try:
            request_data = {
                "model": "gemini-3.5-flash-lite",
                "contents": contents
            }

            if config is not None:
                request_data["config"] = config

            return client.models.generate_content(**request_data)

        except Exception as error:
            status_code = getattr(error, "status_code", None)

            if status_code is None:
                status_code = getattr(error, "code", None)

            if status_code is None:
                match = re.search(
                    r"\b(429|500|502|503|504)\b",
                    str(error)
                )
                status_code = int(match.group(1)) if match else None

            if status_code == 429:
                raise GeminiServiceError(
                    "Gemini usage limit reached. Try again later."
                ) from None

            if status_code not in (500, 502, 503, 504):
                raise

            if attempt == 2:
                raise GeminiServiceError(
                    "Gemini is temporarily unavailable."
                ) from None

            time.sleep(2 ** (attempt + 1))


def stop_speaking():
    with speech_lock:
        engine = speech_engine

    if engine is not None:
        try:
            engine.stop()
        except Exception:
            pass


def set_muted(value):
    global speech_muted

    speech_muted = value

    if value:
        stop_speaking()


def speak(message):
    global speech_engine

    if speech_muted or not message:
        return

    engine = None

    try:
        engine = pyttsx3.init("sapi5")

        with speech_lock:
            speech_engine = engine

        voices = engine.getProperty("voices")

        if voices:
            engine.setProperty("voice", voices[0].id)

        engine.setProperty("rate", 150)
        engine.say(str(message))
        engine.runAndWait()

    except Exception as error:
        print("Speech error:", error)

    finally:
        if engine is not None:
            with speech_lock:
                if speech_engine is engine:
                    speech_engine = None

            try:
                engine.stop()
            except Exception:
                pass


def listen(stop_event=None, timeout=10, phrase_time_limit=15):
    try:
        if stop_event and stop_event.is_set():
            return None

        with sr.Microphone() as source:
            print("Adjusting for background noise...")
            recognizer.adjust_for_ambient_noise(source, duration=1)

            if stop_event and stop_event.is_set():
                return None

            print("Listening...")

            audio = recognizer.listen(
                source,
                timeout=timeout,
                phrase_time_limit=phrase_time_limit
            )

        print("Recognizing...")

        text = recognizer.recognize_google(
            audio,
            language="en-US"
        )

        print("You said:", text)

        return text

    except sr.WaitTimeoutError:
        print("Listening timed out.")
        return None

    except sr.UnknownValueError:
        print("Could not understand the audio.")
        return None

    except sr.RequestError as error:
        print("Speech recognition service error:", error)
        return None

    except Exception as error:
        print("Microphone error:", error)
        return None


def ask_gemini(user_message):
    conversation_history.append({
        "role": "user",
        "parts": [{"text": user_message}]
    })

    try:
        response = generate_gemini_response(
            contents=conversation_history,
            config={
                "system_instruction": SYSTEM_INSTRUCTIONS
            }
        )

        answer = response.text or "I could not generate a response."

        conversation_history.append({
            "role": "model",
            "parts": [{"text": answer}]
        })

        return answer

    except Exception:
        conversation_history.pop()
        raise


def understand_intent(user_message):
    prompt = f"""
You are an intent classification system for a desktop assistant.

Select exactly one intent:

conversation: General questions and normal conversation.
web_search: Explicit online searches and latest news.
open_website: Requests to open a website.
weather: Current weather requests.
rain_forecast: Tomorrow's rain probability or rainfall.

For weather and rain_forecast, extract the city name into query.
If no city is mentioned, return an empty query.
Never guess a city.

Return only valid JSON:
{{"intent": "conversation", "query": "user question"}}

User message: {user_message}
"""

    response = generate_gemini_response(
        contents=prompt,
        config={
            "response_mime_type": "application/json"
        }
    )

    return json.loads(response.text)


def web_search(query):
    if not tavily_api_key:
        return "Tavily API key not found."

    url = "https://api.tavily.com/search"

    headers = {
        "Authorization": f"Bearer {tavily_api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "query": query,
        "search_depth": "fast",
        "max_results": 5,
        "topic": "news",
        "time_range": "month"
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=20
        )

        response.raise_for_status()

        data = response.json()
        results = data.get("results", [])

        if not results:
            return "No search results found."

        formatted_results = []

        for number, item in enumerate(results, start=1):
            formatted_results.append(
                f"{number}. {item.get('title', 'No title')}\n"
                f"URL: {item.get('url', '')}\n"
                f"Information: {item.get('content', 'No description')}"
            )

        return "\n\n".join(formatted_results)

    except requests.exceptions.Timeout:
        return "Search request timed out."

    except requests.exceptions.HTTPError as error:
        return f"Tavily API error: {error.response.status_code}"

    except requests.exceptions.RequestException:
        return "Unable to connect to the search service."

    except ValueError:
        return "Invalid response received from Tavily."


def summarize_search_results(query, search_results):
    prompt = f"""
You are a helpful research assistant.

User question:
{query}

Search results:
{search_results}

Use relevant information from the results.
Give a clear and simple summary.
Mention important dates.
Never invent facts.
Keep the spoken answer concise.
"""

    response = generate_gemini_response(contents=prompt)

    return response.text or "I could not summarize the search results."


def open_website(query):
    websites = {
        "google": "https://www.google.com",
        "youtube": "https://www.youtube.com",
        "github": "https://www.github.com",
        "facebook": "https://www.facebook.com",
        "instagram": "https://www.instagram.com",
        "linkedin": "https://www.linkedin.com"
    }

    website_name = query.lower().strip()

    for prefix in ["open ", "launch ", "visit ", "go to "]:
        if website_name.startswith(prefix):
            website_name = website_name[len(prefix):]
            break

    website_name = website_name.strip(" .,! ?")

    if website_name in websites:
        webbrowser.open(websites[website_name])
        return f"Opening {website_name}."

    return "Sorry, I don't recognize that website yet."


def get_weather(city, forecast_only=False):
    geocoding_url = (
        "https://geocoding-api.open-meteo.com/v1/search"
    )

    geocoding_params = {
        "name": city,
        "count": 1,
        "language": "en",
        "format": "json"
    }

    try:
        location_response = requests.get(
            geocoding_url,
            params=geocoding_params,
            timeout=15
        )

        location_response.raise_for_status()

        location_data = location_response.json()
        locations = location_data.get("results", [])

        if not locations:
            return f"Sorry, I could not find the city {city}."

        location = locations[0]

        latitude = location["latitude"]
        longitude = location["longitude"]
        city_name = location["name"]
        country = location.get("country", "")

        weather_url = (
            "https://api.open-meteo.com/v1/forecast"
        )

        weather_params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": (
                "temperature_2m,"
                "relative_humidity_2m,"
                "apparent_temperature,"
                "weather_code,"
                "wind_speed_10m"
            ),
            "daily": "precipitation_probability_max,rain_sum",
            "forecast_days": 2,
            "timezone": "auto"
        }

        weather_response = requests.get(
            weather_url,
            params=weather_params,
            timeout=15
        )

        weather_response.raise_for_status()

        weather_data = weather_response.json()

        current = weather_data["current"]
        daily = weather_data["daily"]

        rain_probability = daily["precipitation_probability_max"][1]
        rain_amount = daily["rain_sum"][1]
        tomorrow_date = daily["time"][1]

        weather_codes = {
            0: "Clear sky",
            1: "Mainly clear",
            2: "Partly cloudy",
            3: "Overcast",
            45: "Foggy",
            48: "Depositing rime fog",
            51: "Light drizzle",
            53: "Moderate drizzle",
            55: "Dense drizzle",
            61: "Slight rain",
            63: "Moderate rain",
            65: "Heavy rain",
            71: "Slight snowfall",
            73: "Moderate snowfall",
            75: "Heavy snowfall",
            80: "Rain showers",
            81: "Moderate rain showers",
            82: "Heavy rain showers",
            95: "Thunderstorm"
        }

        condition = weather_codes.get(
            current["weather_code"],
            "Unknown weather condition"
        )

        if rain_probability is None:
            rain_prediction = (
                "Rain probability is currently unavailable."
            )
        elif rain_probability <= 20:
            rain_prediction = "Rain is unlikely tomorrow."
        elif rain_probability <= 50:
            rain_prediction = (
                "There is a moderate chance of rain tomorrow."
            )
        elif rain_probability <= 75:
            rain_prediction = "Rain is likely tomorrow."
        else:
            rain_prediction = "Rain is very likely tomorrow."

        probability_text = (
            "unavailable"
            if rain_probability is None
            else f"{rain_probability} percent"
        )

        amount_text = (
            "unavailable"
            if rain_amount is None
            else f"{rain_amount} millimeters"
        )

        if forecast_only:
            return (
                f"Tomorrow in {city_name}, {country}: "
                f"{rain_prediction} "
                f"Rain probability is {probability_text}. "
                f"Expected rainfall is {amount_text}."
            )

        return (
            f"Weather in {city_name}, {country}:\n"
            f"Condition: {condition}\n"
            f"Temperature: {current['temperature_2m']} degrees Celsius\n"
            f"Feels like: {current['apparent_temperature']} degrees Celsius\n"
            f"Humidity: {current['relative_humidity_2m']} percent\n"
            f"Wind speed: {current['wind_speed_10m']} kilometers per hour\n\n"
            f"Tomorrow's forecast ({tomorrow_date}):\n"
            f"{rain_prediction}\n"
            f"Rain probability: {probability_text}\n"
            f"Expected rainfall: {amount_text}"
        )

    except requests.exceptions.Timeout:
        return "Weather request timed out."

    except requests.exceptions.RequestException:
        return "Unable to connect to the weather service."

    except (KeyError, ValueError, IndexError, TypeError):
        return "Unable to process weather information."


def process_message(user_message):
    intent_data = understand_intent(user_message)

    intent = intent_data.get("intent")
    query = intent_data.get("query") or user_message

    if intent == "conversation":
        return ask_gemini(user_message)

    elif intent == "web_search":
        results = web_search(query)

        if results.startswith((
            "Tavily API error:",
            "Search request timed out.",
            "Unable to connect",
            "No search results",
            "Tavily API key not found."
        )):
            return results

        return summarize_search_results(query, results)

    elif intent == "open_website":
        return open_website(query)

    elif intent == "weather":
        if not intent_data.get("query"):
            return "Please mention the city for the weather report."

        return get_weather(intent_data["query"])

    elif intent == "rain_forecast":
        if not intent_data.get("query"):
            return "Please mention the city for the rain forecast."

        return get_weather(
            intent_data["query"],
            forecast_only=True
        )

    return "Sorry, I could not understand that request."


if __name__ == "__main__":
    speak("Advanced Voice Assistant started. How can I help you?")

    while True:
        user_text = listen()

        if not user_text:
            continue

        if is_exit_command(user_text):
            speak("Goodbye! Have a nice day.")
            break

        try:
            answer = process_message(user_text)

            print("Assistant:", answer)

            speak(answer)

        except GeminiServiceError as error:
            print("Gemini:", error)
            speak(str(error))

        except Exception as error:
            print("Error:", error)
            speak("Sorry, something went wrong. Please try again.")
