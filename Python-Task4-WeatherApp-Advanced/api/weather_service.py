
import requests


class WeatherService:

    GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
    WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
    IP_URL = "https://ipinfo.io/json"

    def get_ip_location(self):

        try:
            response = requests.get(
                self.IP_URL,
                timeout=10
            )
            response.raise_for_status()

            data = response.json()

            city = data.get("city")

            if not city:
                raise ValueError("Automatic location could not be detected.")

            return city

        except requests.RequestException as error:
            raise ConnectionError(
                "Unable to detect your location. Please search manually."
            ) from error

    def get_city_coordinates(self, city):

        params = {
            "name": city,
            "count": 1,
            "language": "en",
            "format": "json"
        }

        try:
            response = requests.get(
                self.GEOCODING_URL,
                params=params,
                timeout=10
            )

            response.raise_for_status()
            data = response.json()

            results = data.get("results")

            if not results:
                raise ValueError(
                    "City not found. Please enter a valid city."
                )

            location = results[0]

            return {
                "name": location["name"],
                "country": location.get("country", "Unknown"),
                "latitude": location["latitude"],
                "longitude": location["longitude"]
            }

        except requests.RequestException as error:
            raise ConnectionError(
                "Unable to connect to the weather service."
            ) from error

    def get_weather(self, city):

        location = self.get_city_coordinates(city)

        params = {
            "latitude": location["latitude"],
            "longitude": location["longitude"],

            "current": [
                "temperature_2m",
                "relative_humidity_2m",
                "apparent_temperature",
                "is_day",
                "precipitation",
                "weather_code",
                "wind_speed_10m",
                "wind_direction_10m"
            ],

            "hourly": [
                "temperature_2m",
                "relative_humidity_2m",
                "precipitation_probability",
                "weather_code",
                "wind_speed_10m"
            ],

            "daily": [
                "weather_code",
                "temperature_2m_max",
                "temperature_2m_min",
                "precipitation_probability_max",
                "sunrise",
                "sunset",
                "uv_index_max"
            ],

            "timezone": "auto",
            "forecast_days": 5,
            "forecast_hours": 24
        }

        try:
            response = requests.get(
                self.WEATHER_URL,
                params=params,
                timeout=15
            )

            response.raise_for_status()
            data = response.json()

            return {
                "location": location,
                "current": data["current"],
                "hourly": data["hourly"],
                "daily": data["daily"],
                "timezone": data.get("timezone", "Unknown")
            }

        except requests.RequestException as error:
            raise ConnectionError(
                "Unable to retrieve weather information."
            ) from error
