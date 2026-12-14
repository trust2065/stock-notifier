import unittest
from datetime import datetime
from unittest.mock import Mock, patch
from zoneinfo import ZoneInfo

from weather_notifier import (
    HourlyForecast,
    fetch_weather_forecast,
    format_weather_message,
    recommend_clothing,
)


def make_forecast(
    time: str,
    apparent_temperature: float,
    precipitation_probability: int = 0,
    wind_speed: float = 10,
) -> HourlyForecast:
    return HourlyForecast(
        time=time,
        temperature=apparent_temperature,
        apparent_temperature=apparent_temperature,
        precipitation_probability=precipitation_probability,
        wind_speed=wind_speed,
        weather_code=0,
    )


class WeatherNotifierTests(unittest.TestCase):
    @patch("weather_notifier.requests.get")
    def test_fetch_weather_forecast_selects_sydney_hours(
        self, get: Mock
    ) -> None:
        today = datetime.now(ZoneInfo("Australia/Sydney")).date().isoformat()
        times = [f"{today}T{hour:02}:00" for hour in range(24)]
        get.return_value.json.return_value = {
            "hourly": {
                "time": times,
                "temperature_2m": list(range(24)),
                "apparent_temperature": list(range(24)),
                "precipitation_probability": [0] * 24,
                "wind_speed_10m": [10] * 24,
                "weather_code": [0] * 24,
            }
        }

        forecasts = fetch_weather_forecast()

        self.assertEqual(
            [forecast.time for forecast in forecasts],
            ["08:00 早上", "12:00 中午", "17:00 傍晚"],
        )
        self.assertEqual(
            [forecast.temperature for forecast in forecasts],
            [8, 12, 17],
        )
        request_params = get.call_args.kwargs["params"]
        self.assertEqual(request_params["latitude"], -33.8157)
        self.assertEqual(request_params["longitude"], 151.1668)
        self.assertEqual(request_params["timezone"], "Australia/Sydney")
        get.return_value.raise_for_status.assert_called_once_with()

    def test_warm_day_with_cool_evening_recommends_jacket(self) -> None:
        forecasts = [
            make_forecast("08:00 早上", 18),
            make_forecast("12:00 中午", 25),
            make_forecast("17:00 傍晚", 17),
        ]

        self.assertEqual(
            recommend_clothing(forecasts),
            "穿搭建議：校服短袖，帶外套",
        )

    def test_cold_day_recommends_long_sleeves_and_jacket(self) -> None:
        forecasts = [
            make_forecast("08:00 早上", 12),
            make_forecast("12:00 中午", 16),
            make_forecast("17:00 傍晚", 13),
        ]

        self.assertEqual(
            recommend_clothing(forecasts),
            "穿搭建議：校服長袖，帶外套",
        )

    def test_rain_probability_recommends_rain_gear(self) -> None:
        forecasts = [
            make_forecast("08:00 早上", 18, precipitation_probability=50),
            make_forecast("12:00 中午", 22),
            make_forecast("17:00 傍晚", 19),
        ]

        self.assertEqual(
            recommend_clothing(forecasts),
            "穿搭建議：校服短袖，帶外套，帶雨具",
        )

    def test_message_includes_all_forecast_periods_and_advice(self) -> None:
        forecasts = [
            make_forecast("08:00 早上", 18),
            make_forecast("12:00 中午", 25),
            make_forecast("17:00 傍晚", 17),
        ]

        message = format_weather_message(forecasts)

        self.assertTrue(message.startswith("Lane Cove 今日天氣"))
        self.assertIn("08:00 早上", message)
        self.assertIn("12:00 中午", message)
        self.assertIn("17:00 傍晚", message)
        self.assertIn("穿搭建議：校服短袖，帶外套", message)


if __name__ == "__main__":
    unittest.main()
