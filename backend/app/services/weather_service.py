from typing import Any, Dict, Optional
import httpx
from app.core.config import get_settings

settings = get_settings()

DISTRICT_FALLBACK_COORDS = {
    "bengaluru": (12.9716, 77.5946),
    "mysuru": (12.2958, 76.6394),
    "hubballi": (15.3647, 75.1240),
    "dharwad": (15.4589, 75.0078),
    "belagavi": (15.8497, 74.4977),
    "kolar": (13.1362, 78.1291),
    "hassan": (13.0033, 76.1004),
    "mandya": (12.5218, 76.8951),
    "davanagere": (14.4644, 75.9218),
    "shivamogga": (13.9299, 75.5681),
    "kalaburagi": (17.3297, 76.8343),
    "tumakuru": (13.3379, 77.1173),
    "chitradurga": (14.2251, 76.3980),
}


async def fetch_weather_insights(
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    district: str = "Bengaluru",
) -> Dict[str, Any]:
    """
    Fetch configurable weather observations for agricultural context.
    Supports Open-Meteo (default, keyless) and OpenWeatherMap (when configured).
    Returns graceful unavailable metadata if network/provider is unreachable.
    """
    if latitude is None or longitude is None:
        latitude, longitude = DISTRICT_FALLBACK_COORDS.get(
            district.lower().strip(), (12.9716, 77.5946)
        )

    provider = settings.WEATHER_PROVIDER.lower().strip()
    if provider == "openweathermap" and settings.OPENWEATHERMAP_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(
                    "https://api.openweathermap.org/data/2.5/weather",
                    params={
                        "lat": latitude,
                        "lon": longitude,
                        "appid": settings.OPENWEATHERMAP_API_KEY,
                        "units": "metric",
                    },
                )
            if resp.status_code == 200:
                data = resp.json()
                return {
                    "available": True,
                    "provider": "OpenWeatherMap",
                    "district": district,
                    "latitude": latitude,
                    "longitude": longitude,
                    "temperature_c": data["main"]["temp"],
                    "humidity_pct": data["main"]["humidity"],
                    "condition": data["weather"][0]["description"] if data.get("weather") else None,
                    "wind_speed_kmh": round(float(data.get("wind", {}).get("speed", 0)) * 3.6, 1),
                    "advisory": _build_weather_advisory(
                        data["main"]["temp"], data["main"]["humidity"], 0.0
                    ),
                }
        except Exception as exc:
            return {
                "available": False,
                "provider": "OpenWeatherMap",
                "district": district,
                "error": str(exc),
            }

    # Default: Open-Meteo API
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": latitude,
                    "longitude": longitude,
                    "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
                    "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
                    "timezone": "Asia/Kolkata",
                    "forecast_days": 7,
                },
            )
        if resp.status_code == 200:
            data = resp.json()
            cur = data.get("current", {})
            daily = data.get("daily", {})
            temp = cur.get("temperature_2m")
            humidity = cur.get("relative_humidity_2m")
            precip = cur.get("precipitation", 0.0)
            rain_7d = sum(daily.get("precipitation_sum", []) or [0.0])
            return {
                "available": True,
                "provider": "Open-Meteo",
                "district": district,
                "latitude": latitude,
                "longitude": longitude,
                "temperature_c": temp,
                "humidity_pct": humidity,
                "precipitation_mm": precip,
                "wind_speed_kmh": cur.get("wind_speed_10m"),
                "forecast_7d_rain_mm": round(rain_7d, 1),
                "advisory": _build_weather_advisory(temp, humidity, rain_7d),
            }
        return {
            "available": False,
            "provider": "Open-Meteo",
            "district": district,
            "error": f"Weather provider returned HTTP {resp.status_code}",
        }
    except Exception as exc:
        return {
            "available": False,
            "provider": "Open-Meteo",
            "district": district,
            "error": f"Weather service unreachable: {exc}",
        }


def _build_weather_advisory(
    temp: Optional[float], humidity: Optional[float], rain_7d: float
) -> str:
    if rain_7d >= 40:
        return "Heavy 7-day rainfall forecast: harvest mature perishable crops early and use covered transport to avoid post-harvest spoilage."
    if temp is not None and temp >= 34:
        return "High daytime temperatures expected: transport tomatoes, leafy greens, and fruits during early morning hours."
    if humidity is not None and humidity >= 80:
        return "High humidity may accelerate moisture damage in stored grains/onions; ensure dry ventilated storage."
    return "Moderate weather conditions; standard harvesting and open-mandi transport scheduling apply."
