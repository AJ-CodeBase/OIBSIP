
import customtkinter as ctk
import threading
from datetime import datetime
from tkinter import messagebox

from api.weather_service import WeatherService


# ==========================================
# THEME
# ==========================================

COLORS = {
    "background": "#0B1020",
    "sidebar": "#111A30",
    "panel": "#17233D",
    "panel_light": "#253653",
    "purple": "#815CFF",
    "cyan": "#39D9E6",
    "white": "#F4F7FF",
    "muted": "#9BAAC5",
    "green": "#43D9A3",
    "red": "#FF6B81",
    "orange": "#FFB86B"
}


# ==========================================
# WEATHER CODES
# ==========================================

WEATHER_CODES = {
    0: ("Clear Sky", "☀"),
    1: ("Mainly Clear", "🌤"),
    2: ("Partly Cloudy", "⛅"),
    3: ("Overcast", "☁"),
    45: ("Foggy", "🌫"),
    48: ("Rime Fog", "🌫"),
    51: ("Light Drizzle", "🌦"),
    53: ("Drizzle", "🌦"),
    55: ("Heavy Drizzle", "🌧"),
    56: ("Freezing Drizzle", "🌨"),
    57: ("Heavy Freezing Drizzle", "🌨"),
    61: ("Light Rain", "🌧"),
    63: ("Rain", "🌧"),
    65: ("Heavy Rain", "🌧"),
    66: ("Freezing Rain", "🌨"),
    67: ("Heavy Freezing Rain", "🌨"),
    71: ("Light Snow", "🌨"),
    73: ("Snow", "❄"),
    75: ("Heavy Snow", "❄"),
    77: ("Snow Grains", "❄"),
    80: ("Rain Showers", "🌦"),
    81: ("Rain Showers", "🌧"),
    82: ("Heavy Showers", "⛈"),
    85: ("Snow Showers", "🌨"),
    86: ("Heavy Snow Showers", "❄"),
    95: ("Thunderstorm", "⛈"),
    96: ("Thunderstorm", "⛈"),
    99: ("Heavy Thunderstorm", "⛈")
}


# ==========================================
# MAIN APPLICATION
# ==========================================

class WeatherDashboard(ctk.CTk):

    def __init__(self):

        super().__init__()

        self.title("NEXUS WEATHER 2.0")
        self.geometry("1250x850")
        self.minsize(1000, 700)

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.configure(fg_color=COLORS["background"])

        self.weather_service = WeatherService()

        self.last_city = "Faisalabad"
        self.is_loading = False
        self.unit = "C"
        self.weather_data = None

        self.create_layout()

        self.after(
            500,
            lambda: self.search_city("Faisalabad")
        )

    # ======================================
    # LAYOUT
    # ======================================

    def create_layout(self):

        self.sidebar = ctk.CTkFrame(
            self,
            width=215,
            corner_radius=0,
            fg_color=COLORS["sidebar"]
        )

        self.sidebar.pack(
            side="left",
            fill="y"
        )

        self.sidebar.pack_propagate(False)

        self.create_sidebar()

        self.main_area = ctk.CTkScrollableFrame(
            self,
            fg_color=COLORS["background"],
            corner_radius=0
        )

        self.main_area.pack(
            side="right",
            fill="both",
            expand=True,
            padx=25,
            pady=20
        )

        self.create_header()
        self.create_current_weather()
        self.create_details()
        self.create_hourly_forecast()
        self.create_daily_forecast()
        self.create_footer()

    # ======================================
    # SIDEBAR
    # ======================================

    def create_sidebar(self):

        ctk.CTkLabel(
            self.sidebar,
            text="◈ NEXUS",
            font=("Arial", 27, "bold"),
            text_color=COLORS["cyan"]
        ).pack(pady=(35, 5))

        ctk.CTkLabel(
            self.sidebar,
            text="WEATHER 2.0",
            font=("Arial", 12, "bold"),
            text_color=COLORS["muted"]
        ).pack(pady=(0, 45))

        ctk.CTkLabel(
            self.sidebar,
            text="MAIN MENU",
            font=("Arial", 11, "bold"),
            text_color=COLORS["muted"]
        ).pack(anchor="w", padx=22, pady=(0, 12))

        self.menu_button(
            "☀   Dashboard",
            self.scroll_top
        )

        self.menu_button(
            "⌕   Search City",
            self.focus_search
        )

        self.menu_button(
            "◷   Hourly Forecast",
            self.scroll_hourly
        )

        self.menu_button(
            "▦   5-Day Forecast",
            self.scroll_daily
        )

        ctk.CTkFrame(
            self.sidebar,
            height=2,
            fg_color=COLORS["panel_light"]
        ).pack(fill="x", padx=20, pady=30)

        ctk.CTkLabel(
            self.sidebar,
            text="WEATHER DATA",
            font=("Arial", 11, "bold"),
            text_color=COLORS["muted"]
        ).pack(pady=5)

        ctk.CTkLabel(
            self.sidebar,
            text="Powered by Open-Meteo",
            font=("Arial", 11),
            text_color=COLORS["cyan"]
        ).pack(pady=5)

        ctk.CTkLabel(
            self.sidebar,
            text="NEXUS WEATHER\nVersion 2.0",
            font=("Arial", 11),
            text_color=COLORS["muted"]
        ).pack(side="bottom", pady=25)

    def menu_button(self, text, command):

        ctk.CTkButton(
            self.sidebar,
            text=text,
            anchor="w",
            height=43,
            corner_radius=10,
            fg_color="transparent",
            hover_color=COLORS["panel_light"],
            text_color=COLORS["white"],
            font=("Arial", 13, "bold"),
            command=command
        ).pack(fill="x", padx=15, pady=5)

    # ======================================
    # HEADER
    # ======================================

    def create_header(self):

        header = ctk.CTkFrame(
            self.main_area,
            fg_color="transparent"
        )

        header.pack(fill="x", pady=(0, 20))

        title_area = ctk.CTkFrame(
            header,
            fg_color="transparent"
        )

        title_area.pack(side="left")

        ctk.CTkLabel(
            title_area,
            text="Weather Dashboard",
            font=("Arial", 27, "bold"),
            text_color=COLORS["white"]
        ).pack(anchor="w")

        self.date_label = ctk.CTkLabel(
            title_area,
            text=datetime.now().strftime("%A, %d %B %Y"),
            font=("Arial", 12),
            text_color=COLORS["muted"]
        )

        self.date_label.pack(anchor="w", pady=4)

        search_area = ctk.CTkFrame(
            header,
            fg_color="transparent"
        )

        search_area.pack(side="right")

        self.city_entry = ctk.CTkEntry(
            search_area,
            width=180,
            height=40,
            placeholder_text="Enter city...",
            corner_radius=10,
            border_color=COLORS["purple"],
            fg_color=COLORS["panel"],
            text_color=COLORS["white"]
        )

        self.city_entry.pack(side="left", padx=4)

        self.city_entry.bind(
            "<Return>",
            lambda event: self.search_city()
        )

        self.search_button = ctk.CTkButton(
            search_area,
            text="SEARCH",
            width=80,
            height=40,
            fg_color=COLORS["purple"],
            hover_color="#6945D9",
            command=self.search_city
        )

        self.search_button.pack(side="left", padx=4)

        self.refresh_button = ctk.CTkButton(
            search_area,
            text="↻",
            width=40,
            height=40,
            font=("Arial", 20),
            fg_color=COLORS["panel_light"],
            hover_color=COLORS["purple"],
            command=self.refresh_weather
        )

        self.refresh_button.pack(side="left", padx=4)

        self.location_button = ctk.CTkButton(
            search_area,
            text="LOCATE ME",
            width=95,
            height=40,
            font=("Arial", 11, "bold"),
            fg_color=COLORS["panel_light"],
            hover_color=COLORS["purple"],
            command=self.detect_location
        )

        self.location_button.pack(side="left", padx=4)

    # ======================================
    # CURRENT WEATHER
    # ======================================

    def create_current_weather(self):

        self.current_card = ctk.CTkFrame(
            self.main_area,
            height=245,
            corner_radius=20,
            fg_color=COLORS["panel"]
        )

        self.current_card.pack(
            fill="x",
            pady=(0, 20)
        )

        self.current_card.pack_propagate(False)

        left = ctk.CTkFrame(
            self.current_card,
            fg_color="transparent"
        )

        left.pack(
            side="left",
            fill="both",
            expand=True,
            padx=30,
            pady=22
        )

        ctk.CTkLabel(
            left,
            text="CURRENT WEATHER",
            font=("Arial", 12, "bold"),
            text_color=COLORS["cyan"]
        ).pack(anchor="w")

        self.location_label = ctk.CTkLabel(
            left,
            text="Loading location...",
            font=("Arial", 23, "bold"),
            text_color=COLORS["white"]
        )

        self.location_label.pack(anchor="w", pady=(12, 3))

        self.condition_label = ctk.CTkLabel(
            left,
            text="Fetching weather...",
            font=("Arial", 14),
            text_color=COLORS["muted"]
        )

        self.condition_label.pack(anchor="w")

        self.temperature_label = ctk.CTkLabel(
            left,
            text="--°C",
            font=("Arial", 53, "bold"),
            text_color=COLORS["white"]
        )

        self.temperature_label.pack(anchor="w", pady=(5, 0))

        self.secondary_temperature = ctk.CTkLabel(
            left,
            text="--°F",
            font=("Arial", 14),
            text_color=COLORS["cyan"]
        )

        self.secondary_temperature.pack(anchor="w")

        self.current_icon = ctk.CTkLabel(
            self.current_card,
            text="☀",
            font=("Arial", 100),
            text_color=COLORS["orange"]
        )

        self.current_icon.pack(side="right", padx=60)

    # ======================================
    # TEMPERATURE UNIT TOGGLE
    # ======================================

    def create_details(self):

        heading = ctk.CTkFrame(
            self.main_area,
            fg_color="transparent"
        )

        heading.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            heading,
            text="Weather Details",
            font=("Arial", 19, "bold"),
            text_color=COLORS["white"]
        ).pack(side="left")

        self.unit_button = ctk.CTkButton(
            heading,
            text="°C / °F",
            width=85,
            height=32,
            corner_radius=9,
            fg_color=COLORS["purple"],
            hover_color="#6945D9",
            command=self.toggle_unit
        )

        self.unit_button.pack(side="right")

        self.details_frame = ctk.CTkFrame(
            self.main_area,
            fg_color="transparent"
        )

        self.details_frame.pack(fill="x", pady=(0, 22))

        self.detail_values = {}

        details = [
            ("Feels Like", "🌡"),
            ("Humidity", "💧"),
            ("Wind Speed", "💨"),
            ("Precipitation", "🌧"),
            ("Wind Direction", "🧭")
        ]

        for title, icon in details:

            card = ctk.CTkFrame(
                self.details_frame,
                height=105,
                corner_radius=15,
                fg_color=COLORS["panel"]
            )

            card.pack(
                side="left",
                fill="both",
                expand=True,
                padx=4
            )

            card.pack_propagate(False)

            ctk.CTkLabel(
                card,
                text=f"{icon} {title}",
                font=("Arial", 11),
                text_color=COLORS["muted"]
            ).pack(anchor="w", padx=10, pady=(15, 8))

            value = ctk.CTkLabel(
                card,
                text="--",
                font=("Arial", 18, "bold"),
                text_color=COLORS["white"]
            )

            value.pack(anchor="w", padx=10)

            self.detail_values[title] = value

    # ======================================
    # HOURLY FORECAST
    # ======================================

    def create_hourly_forecast(self):

        self.hourly_heading = ctk.CTkLabel(
            self.main_area,
            text="Next 6 Hours",
            font=("Arial", 19, "bold"),
            text_color=COLORS["white"]
        )

        self.hourly_heading.pack(anchor="w", pady=(0, 12))

        self.hourly_frame = ctk.CTkFrame(
            self.main_area,
            fg_color="transparent",
            height=175
        )

        self.hourly_frame.pack(
            fill="x",
            pady=(0, 22)
        )

        self.hourly_frame.pack_propagate(False)

        self.hourly_cards = []

        for index in range(6):

            card = ctk.CTkFrame(
                self.hourly_frame,
                corner_radius=15,
                fg_color=COLORS["panel"]
            )

            card.pack(
                side="left",
                fill="both",
                expand=True,
                padx=4
            )

            time_label = ctk.CTkLabel(
                card,
                text="--:--",
                font=("Arial", 12, "bold"),
                text_color=COLORS["muted"]
            )

            time_label.pack(pady=(15, 5))

            icon_label = ctk.CTkLabel(
                card,
                text="☀",
                font=("Arial", 28)
            )

            icon_label.pack(pady=5)

            temp_label = ctk.CTkLabel(
                card,
                text="--°",
                font=("Arial", 18, "bold"),
                text_color=COLORS["white"]
            )

            temp_label.pack(pady=4)

            rain_label = ctk.CTkLabel(
                card,
                text="Rain --%",
                font=("Arial", 10),
                text_color=COLORS["cyan"]
            )

            rain_label.pack(pady=(3, 10))

            self.hourly_cards.append({
                "time": time_label,
                "icon": icon_label,
                "temp": temp_label,
                "rain": rain_label
            })

    # ======================================
    # DAILY FORECAST
    # ======================================

    def create_daily_forecast(self):

        self.daily_heading = ctk.CTkLabel(
            self.main_area,
            text="5-Day Forecast",
            font=("Arial", 19, "bold"),
            text_color=COLORS["white"]
        )

        self.daily_heading.pack(anchor="w", pady=(0, 12))

        self.daily_frame = ctk.CTkFrame(
            self.main_area,
            fg_color="transparent",
            height=205
        )

        self.daily_frame.pack(
            fill="x",
            pady=(0, 15)
        )

        self.daily_frame.pack_propagate(False)

        self.daily_cards = []

        for index in range(5):

            card = ctk.CTkFrame(
                self.daily_frame,
                corner_radius=15,
                fg_color=COLORS["panel"]
            )

            card.pack(
                side="left",
                fill="both",
                expand=True,
                padx=4
            )

            day = ctk.CTkLabel(
                card,
                text="---",
                font=("Arial", 12, "bold"),
                text_color=COLORS["muted"]
            )

            day.pack(pady=(15, 5))

            icon = ctk.CTkLabel(
                card,
                text="☀",
                font=("Arial", 30)
            )

            icon.pack(pady=4)

            condition = ctk.CTkLabel(
                card,
                text="---",
                font=("Arial", 10),
                text_color=COLORS["muted"]
            )

            condition.pack(pady=3)

            high = ctk.CTkLabel(
                card,
                text="--°",
                font=("Arial", 18, "bold"),
                text_color=COLORS["white"]
            )

            high.pack(pady=(5, 0))

            low = ctk.CTkLabel(
                card,
                text="Low: --°",
                font=("Arial", 11),
                text_color=COLORS["cyan"]
            )

            low.pack(pady=3)

            rain = ctk.CTkLabel(
                card,
                text="Rain: --%",
                font=("Arial", 10),
                text_color=COLORS["muted"]
            )

            rain.pack(pady=(3, 10))

            self.daily_cards.append({
                "day": day,
                "icon": icon,
                "condition": condition,
                "high": high,
                "low": low,
                "rain": rain
            })

    # ======================================
    # FOOTER
    # ======================================

    def create_footer(self):

        self.status_label = ctk.CTkLabel(
            self.main_area,
            text="Ready",
            font=("Arial", 11),
            text_color=COLORS["muted"]
        )

        self.status_label.pack(
            anchor="w",
            pady=(5, 15)
        )

    # ======================================
    # CITY SEARCH
    # ======================================

    def search_city(self, city=None):

        if self.is_loading:
            return

        if city is None:
            city = self.city_entry.get().strip()

        if not city:
            messagebox.showwarning(
                "City Required",
                "Please enter a city name."
            )
            return

        city = city.strip()

        if not city:
            return

        self.city_entry.delete(0, "end")
        self.city_entry.insert(0, city)

        self.last_city = city

        self.start_loading(
            f"Fetching weather for {city}..."
        )

        threading.Thread(
            target=self.fetch_weather,
            args=(city,),
            daemon=True
        ).start()

    # ======================================
    # AUTO LOCATION
    # ======================================

    def detect_location(self):

        if self.is_loading:
            return

        self.start_loading(
            "Detecting your approximate location..."
        )

        threading.Thread(
            target=self.fetch_ip_location,
            daemon=True
        ).start()

    def fetch_ip_location(self):

        try:

            city = self.weather_service.get_ip_location()

            self.after(
                0,
                lambda: self.search_city(city)
            )

        except Exception as error:

            message = str(error)

            self.after(
                0,
                lambda: self.show_error(message)
            )

    # ======================================
    # REFRESH
    # ======================================

    def refresh_weather(self):

        if not self.is_loading:
            self.search_city(self.last_city)

    # ======================================
    # LOADING
    # ======================================

    def start_loading(self, message):

        self.is_loading = True

        self.search_button.configure(
            state="disabled",
            text="LOADING"
        )

        self.refresh_button.configure(
            state="disabled"
        )

        self.location_button.configure(
            state="disabled"
        )

        self.status_label.configure(
            text=message,
            text_color=COLORS["cyan"]
        )

    def finish_loading(self):

        self.is_loading = False

        self.search_button.configure(
            state="normal",
            text="SEARCH"
        )

        self.refresh_button.configure(
            state="normal"
        )

        self.location_button.configure(
            state="normal"
        )

    # ======================================
    # API REQUEST
    # ======================================

    def fetch_weather(self, city):

        try:

            data = self.weather_service.get_weather(city)

            self.after(
                0,
                lambda result=data: self.update_dashboard(result)
            )

        except Exception as error:

            message = str(error)

            self.after(
                0,
                lambda: self.show_error(message)
            )

    # ======================================
    # TEMPERATURE CONVERSION
    # ======================================

    def convert_temperature(self, value):

        if self.unit == "F":
            return (value * 9 / 5) + 32

        return value

    def temperature_text(self, value):

        converted = self.convert_temperature(value)

        return f"{converted:.1f}°{self.unit}"

    def toggle_unit(self):

        if self.unit == "C":
            self.unit = "F"
        else:
            self.unit = "C"

        self.unit_button.configure(
            text=f"Switch to {'°C' if self.unit == 'F' else '°F'}"
        )

        if self.weather_data:
            self.update_dashboard(
                self.weather_data,
                show_status=False
            )

    # ======================================
    # UPDATE DASHBOARD
    # ======================================

    def update_dashboard(self, data, show_status=True):

        self.weather_data = data

        location = data["location"]
        current = data["current"]
        hourly = data["hourly"]
        daily = data["daily"]

        self.location_label.configure(
            text=f'{location["name"]}, {location["country"]}'
        )

        condition, icon = WEATHER_CODES.get(
            current["weather_code"],
            ("Unknown", "🌤")
        )

        self.condition_label.configure(
            text=condition
        )

        self.current_icon.configure(
            text=icon
        )

        temperature = current["temperature_2m"]

        self.temperature_label.configure(
            text=self.temperature_text(temperature)
        )

        fahrenheit = (temperature * 9 / 5) + 32
        celsius = temperature

        self.secondary_temperature.configure(
            text=(
                f"{celsius:.1f}°C  |  {fahrenheit:.1f}°F"
            )
        )

        # Weather details

        self.detail_values["Feels Like"].configure(
            text=self.temperature_text(
                current["apparent_temperature"]
            )
        )

        self.detail_values["Humidity"].configure(
            text=f'{current["relative_humidity_2m"]}%'
        )

        self.detail_values["Wind Speed"].configure(
            text=f'{current["wind_speed_10m"]} km/h'
        )

        self.detail_values["Precipitation"].configure(
            text=f'{current["precipitation"]} mm'
        )

        self.detail_values["Wind Direction"].configure(
            text=f'{current["wind_direction_10m"]}°'
        )

        # Hourly forecast

        hourly_times = hourly["time"]

        current_time = datetime.fromisoformat(
            current["time"]
        )

        upcoming_indices = []

        for index, time_text in enumerate(hourly_times):

            forecast_time = datetime.fromisoformat(time_text)

            if forecast_time > current_time:
                upcoming_indices.append(index)

            if len(upcoming_indices) == 6:
                break

        for card_index, card in enumerate(self.hourly_cards):

            if card_index >= len(upcoming_indices):
                card["time"].configure(text="--")
                card["temp"].configure(text="--")
                card["rain"].configure(text="Rain --%")
                continue

            index = upcoming_indices[card_index]

            forecast_time = datetime.fromisoformat(
                hourly_times[index]
            )

            code = hourly["weather_code"][index]

            forecast_condition, forecast_icon = WEATHER_CODES.get(
                code,
                ("Unknown", "🌤")
            )

            card["time"].configure(
                text=forecast_time.strftime("%I %p")
            )

            card["icon"].configure(
                text=forecast_icon
            )

            card["temp"].configure(
                text=self.temperature_text(
                    hourly["temperature_2m"][index]
                )
            )

            rain = hourly["precipitation_probability"][index]

            card["rain"].configure(
                text=f"Rain {rain if rain is not None else 0}%"
            )

        # Five-day forecast

        for index, card in enumerate(self.daily_cards):

            date = datetime.strptime(
                daily["time"][index],
                "%Y-%m-%d"
            )

            code = daily["weather_code"][index]

            forecast_condition, forecast_icon = WEATHER_CODES.get(
                code,
                ("Unknown", "🌤")
            )

            card["day"].configure(
                text=date.strftime("%a, %d")
            )

            card["icon"].configure(
                text=forecast_icon
            )

            card["condition"].configure(
                text=forecast_condition
            )

            card["high"].configure(
                text=self.temperature_text(
                    daily["temperature_2m_max"][index]
                )
            )

            card["low"].configure(
                text="Low: " + self.temperature_text(
                    daily["temperature_2m_min"][index]
                )
            )

            rain = daily["precipitation_probability_max"][index]

            card["rain"].configure(
                text=f"Rain: {rain if rain is not None else 0}%"
            )

        if show_status:

            self.status_label.configure(
                text="Weather updated successfully",
                text_color=COLORS["green"]
            )

            self.finish_loading()

    # ======================================
    # ERROR HANDLING
    # ======================================

    def show_error(self, error):

        self.status_label.configure(
            text="Unable to update weather",
            text_color=COLORS["red"]
        )

        self.finish_loading()

        messagebox.showerror(
            "Weather Error",
            error
        )

    # ======================================
    # NAVIGATION
    # ======================================

    def scroll_top(self):

        self.main_area._parent_canvas.yview_moveto(0)

    def focus_search(self):

        self.scroll_top()

        self.after(
            150,
            self.city_entry.focus_set
        )

    def scroll_hourly(self):

        self.main_area._parent_canvas.yview_moveto(0.48)

    def scroll_daily(self):

        self.main_area._parent_canvas.yview_moveto(0.72)


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    app = WeatherDashboard()
    app.mainloop()
