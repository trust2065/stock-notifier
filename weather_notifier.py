from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

SYDNEY_TIMEZONE = "Australia/Sydney"
WEATHER_LOCATION = "Lane Cove"
WEATHER_LATITUDE = -33.8157
WEATHER_LONGITUDE = 151.1668
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
FORECAST_TIMES = (
    ("早上", 8),
    ("中午", 12),
    ("傍晚", 17),
)


@dataclass(frozen=True)
class HourlyForecast:
    time: str
    temperature: float
    apparent_temperature: float
    precipitation_probability: int
    wind_speed: float
    weather_code: int


def _weather_description(code: int) -> str:
    if code == 0:
        return "晴朗"
    if code in (1, 2, 3):
        return "多雲"
    if code in (45, 48):
        return "有霧"
    if code in (51, 53, 55, 56, 57):
        return "毛毛雨"
    if code in (61, 63, 65, 66, 67, 80, 81, 82):
        return "有雨"
    if code in (71, 73, 75, 77, 85, 86):
        return "有雪"
    if code in (95, 96, 99):
        return "雷雨"
    return "天氣多變"


def fetch_weather_forecast() -> list[HourlyForecast]:
    response = requests.get(
        OPEN_METEO_URL,
        params={
            "latitude": WEATHER_LATITUDE,
            "longitude": WEATHER_LONGITUDE,
            "hourly": (
                "temperature_2m,apparent_temperature,"
                "precipitation_probability,wind_speed_10m,weather_code"
            ),
            "timezone": SYDNEY_TIMEZONE,
            "forecast_days": 1,
        },
        timeout=15,
    )
    response.raise_for_status()

    payload = response.json()
    hourly = payload.get("hourly")
    if not isinstance(hourly, dict):
        raise ValueError("Weather response is missing hourly forecast data")

    times = hourly.get("time")
    if not isinstance(times, list):
        raise ValueError("Weather response is missing hourly forecast times")

    fields = (
        "temperature_2m",
        "apparent_temperature",
        "precipitation_probability",
        "wind_speed_10m",
        "weather_code",
    )
    values = {field: hourly.get(field) for field in fields}
    if any(not isinstance(items, list) or len(items) != len(times) for items in values.values()):
        raise ValueError("Weather response has incomplete hourly forecast data")

    today = datetime.now(ZoneInfo(SYDNEY_TIMEZONE)).date()
    forecasts = []
    for label, target_hour in FORECAST_TIMES:
        index = next(
            (
                i
                for i, timestamp in enumerate(times)
                if (forecast_time := datetime.fromisoformat(timestamp)).date() == today
                and forecast_time.hour == target_hour
            ),
            None,
        )
        if index is None:
            raise ValueError(f"Weather response is missing today's {target_hour:02}:00 forecast")

        forecasts.append(
            HourlyForecast(
                time=f"{target_hour:02}:00 {label}",
                temperature=float(values["temperature_2m"][index]),
                apparent_temperature=float(values["apparent_temperature"][index]),
                precipitation_probability=int(
                    values["precipitation_probability"][index]
                ),
                wind_speed=float(values["wind_speed_10m"][index]),
                weather_code=int(values["weather_code"][index]),
            )
        )

    return forecasts


def recommend_clothing(forecasts: list[HourlyForecast]) -> str:
    if not forecasts:
        raise ValueError("At least one forecast is required for clothing advice")

    feels_like = [forecast.apparent_temperature for forecast in forecasts]
    coldest = min(feels_like)
    warmest = max(feels_like)
    temperature_range = warmest - coldest

    shirt = "校服短袖" if warmest >= 22 and coldest > 14 else "校服長袖"
    recommendation = f"穿搭建議：{shirt}"

    if coldest <= 18 or temperature_range >= 7 or max(
        forecast.wind_speed for forecast in forecasts
    ) >= 25:
        recommendation += "，帶外套"
    if max(forecast.precipitation_probability for forecast in forecasts) >= 40:
        recommendation += "，帶雨具"

    return recommendation


def format_weather_message(forecasts: list[HourlyForecast]) -> str:
    lines = [f"{WEATHER_LOCATION} 今日天氣"]
    for forecast in forecasts:
        description = _weather_description(forecast.weather_code)
        lines.append(
            f"{forecast.time}：{forecast.temperature:.0f}°C"
            f"（體感 {forecast.apparent_temperature:.0f}°C，{description}，"
            f"降雨 {forecast.precipitation_probability}%，"
            f"風速 {forecast.wind_speed:.0f} km/h）"
        )
    lines.append(recommend_clothing(forecasts))
    return "\n".join(lines)


def main() -> None:
    from send_message import send_telegram

    forecasts = fetch_weather_forecast()
    message = format_weather_message(forecasts)
    send_telegram(message)
    print(message)


if __name__ == "__main__":
    main()
