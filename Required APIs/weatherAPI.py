import config
from net import get_json

# Calgary, used when no coordinates are configured
DEFAULT_LATITUDE = "51.0804"
DEFAULT_LONGITUDE = "-114.1319"


def coordinate(name, value, limit):
    try:
        number = float(value)
    except ValueError:
        raise ValueError(name + " is not a number")
    if not -limit <= number <= limit:
        raise ValueError(name + " is out of range")
    return "{:.4f}".format(number)


def weather_url(latitude, longitude):
    return (
        "https://api.open-meteo.com/v1/forecast?latitude={}&longitude={}"
        "&hourly=temperature_2m,rain,showers,snow_depth,cloud_cover"
        "&timezone=auto&forecast_days=1&forecast_hours=1"
    ).format(
        coordinate("WEATHER_LATITUDE", latitude, 90),
        coordinate("WEATHER_LONGITUDE", longitude, 180))


def parse_weather(forecast):
    # Returns None when the reply has no temperature. Other readings may be null.
    try:
        hourly = forecast["hourly"]
        temperatures = hourly["temperature_2m"]
        round(temperatures[0])  # Rejects null and non-numeric temperatures

        readings = []
        for name in ("rain", "showers", "snow_depth", "cloud_cover"):
            values = hourly.get(name)
            readings.append(values[0] if values else None)
        rain, showers, snow_depth, cloud_cover = readings
        if snow_depth is not None:
            snow_depth = round(snow_depth * 100, 1)  # m to cm
    except (AttributeError, IndexError, KeyError, TypeError):
        return None

    stat = "Rain: {} mm, Showers: {} mm, Snow depth: {} cm, Cloud Cover: {}%".format(
        *["n/a" if value is None else value for value in (rain, showers, snow_depth, cloud_cover)])
    return {"stat": stat, "temp": temperatures}


def weather_stats():
    # Returns {"stat": str, "temp": list}, or None if the data is unavailable.
    url = weather_url(
        config.get("WEATHER_LATITUDE", DEFAULT_LATITUDE),
        config.get("WEATHER_LONGITUDE", DEFAULT_LONGITUDE))
    forecast = get_json(url, "Weather")
    if forecast is None:
        return None
    weather = parse_weather(forecast)
    if weather is None:
        print("Weather reply has no usable temperature")
    return weather
