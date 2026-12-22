"""Offline tests: the Pico hardware modules, Wi-Fi and HTTP are all faked."""
import contextlib
import io
import os
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for folder in ("Required Libraries", "Required APIs", ""):
    sys.path.insert(0, os.path.join(ROOT, folder))


class FakeNeopixel:
    def __init__(self, num_leds, *args):
        self.pixels = [(0, 0, 0)] * num_leds
        self.frames = []

    def fill(self, color):
        self.pixels = [color] * len(self.pixels)

    def set_pixel(self, index, color):
        self.pixels[index] = color

    def show(self):
        self.frames.append(list(self.pixels))


class FakeLcd:
    def __init__(self, *args):
        self.lines = []

    def putstr(self, text):
        self.lines.append(text)

    def move_to(self, x, y):
        pass


class FakeWlan:
    def __init__(self, connects=True, connected=False):
        self.connects = connects
        self.connected = connected
        self.credentials = None

    def active(self, on):
        pass

    def isconnected(self):
        return self.connected

    def connect(self, *credentials):
        self.credentials = credentials
        self.connected = self.connects


class FakeResponse:
    def __init__(self, body=None, status_code=200, error=None):
        self.body = body
        self.status_code = status_code
        self.error = error
        self.closed = False

    def json(self):
        if self.error:
            raise self.error
        return self.body

    def close(self):
        self.closed = True


def fake_module(name, **attributes):
    module = types.ModuleType(name)
    module.__dict__.update(attributes)
    sys.modules[name] = module


def no_network(*args, **kwargs):
    raise AssertionError("unexpected network access")


fake_module("machine", Pin=mock.MagicMock(), PWM=mock.MagicMock(), I2C=mock.MagicMock(), RTC=mock.MagicMock())
fake_module("network", STA_IF=0, WLAN=no_network)
fake_module("urequests", get=no_network)
fake_module("utime")
fake_module("neopixel", Neopixel=FakeNeopixel)
fake_module("pico_i2c_lcd", I2cLcd=FakeLcd)
sys.modules["machine"].RTC.return_value.datetime.return_value = (2026, 1, 2, 4, 0, 0, 0, 0)

import config
import main
import net
import servo
import stock_led
import stockAPI
import weatherAPI

TOKEN = "0123456789abcdef"
PRICE = {"close": 103.5, "open": 100, "high": 104.25, "low": 99, "adjClose": 103.5, "adjOpen": 100}
FORECAST = {"hourly": {
    "temperature_2m": [17.6], "rain": [0.2], "showers": [0.0], "snow_depth": [0.07], "cloud_cover": [75]}}


class OfflineTestCase(unittest.TestCase):
    """Connected Wi-Fi, valid settings, no real sleeping, and captured output."""

    settings = {"WIFI_SSID": "home", "WIFI_PASSWORD": "pass", "TIINGO_TOKEN": TOKEN}

    def setUp(self):
        self.wlan = FakeWlan(connected=True)
        self.http_get = mock.Mock(side_effect=no_network)
        self.output = io.StringIO()
        for context in (
            mock.patch.object(net.network, "WLAN", lambda interface: self.wlan),
            mock.patch.object(net.urequests, "get", self.http_get),
            mock.patch.object(config, "read_env_file", lambda: {}),
            mock.patch.dict(os.environ, self.settings, clear=True),
            mock.patch("time.sleep"),
            contextlib.redirect_stdout(self.output),
        ):
            self.enterContext(context)

    def reply(self, *args, **kwargs):
        response = FakeResponse(*args, **kwargs)
        self.http_get.side_effect = None
        self.http_get.return_value = response
        return response


class ConfigTests(unittest.TestCase):
    def test_parses_comments_quotes_and_special_characters(self):
        text = "\ufeff# comment\r\nWIFI_SSID = my home \r\n\r\nWIFI_PASSWORD=a=b#c\r\nQUOTED=\" x \"\r\njunk\r\n"
        self.assertEqual(config.parse_env(text), {
            "WIFI_SSID": "my home", "WIFI_PASSWORD": "a=b#c", "QUOTED": " x "})

    def test_example_file_has_no_values(self):
        values = config.read_env_file(os.path.join(ROOT, ".env.example"))
        self.assertEqual(values, {"WIFI_SSID": "", "WIFI_PASSWORD": "", "TIINGO_TOKEN": ""})

    def test_priority_is_environment_then_file_then_default(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.chdir(folder):
            self.assertEqual(config.get("STOCK_TICKER", "AAPL"), "AAPL")
            with open(".env", "w", encoding="utf-8") as env_file:
                env_file.write("STOCK_TICKER=MSFT\n")
            with mock.patch.dict(os.environ, clear=True):
                self.assertEqual(config.get("STOCK_TICKER", "AAPL"), "MSFT")
            with mock.patch.dict(os.environ, {"STOCK_TICKER": "TSLA"}):
                self.assertEqual(config.get("STOCK_TICKER", "AAPL"), "TSLA")

    def test_works_without_getenv_like_the_pico(self):
        with mock.patch.object(config, "os", types.SimpleNamespace()), \
                mock.patch.object(config, "read_env_file", lambda: {"STOCK_TICKER": "MSFT"}):
            self.assertEqual(config.get("STOCK_TICKER"), "MSFT")


class ConnectTests(OfflineTestCase):
    def test_connects_with_password(self):
        self.wlan = FakeWlan()
        self.assertTrue(net.connect())
        self.assertEqual(self.wlan.credentials, ("home", "pass"))

    def test_open_network_sends_no_password(self):
        self.wlan = FakeWlan()
        os.environ["WIFI_PASSWORD"] = ""
        self.assertTrue(net.connect())
        self.assertEqual(self.wlan.credentials, ("home",))

    def test_gives_up_after_timeout(self):
        self.wlan = FakeWlan(connects=False)
        self.assertFalse(net.connect(timeout_s=3))

    def test_missing_ssid_is_a_configuration_error(self):
        self.wlan = FakeWlan()
        del os.environ["WIFI_SSID"]
        with self.assertRaisesRegex(ValueError, "WIFI_SSID"):
            net.connect()


class GetJsonTests(OfflineTestCase):
    url = "https://example.test/?token=" + TOKEN

    def test_success_uses_timeout_and_closes(self):
        response = self.reply([1])
        self.assertEqual(net.get_json(self.url, "Stock"), [1])
        self.http_get.assert_called_once_with(self.url, timeout=net.HTTP_TIMEOUT_S)
        self.assertTrue(response.closed)

    def test_http_error_closes_response(self):
        response = self.reply(status_code=401)
        self.assertIsNone(net.get_json(self.url, "Stock"))
        self.assertTrue(response.closed)
        self.assertIn("401", self.output.getvalue())

    def test_invalid_json_closes_response(self):
        response = self.reply(error=ValueError("syntax error in JSON"))
        self.assertIsNone(net.get_json(self.url, "Stock"))
        self.assertTrue(response.closed)

    def test_connection_failures_return_none_without_logging_the_token(self):
        for error in (OSError(110, self.url), IndexError(), NotImplementedError(self.url)):
            with self.subTest(error=type(error).__name__):
                self.http_get.side_effect = error
                self.assertIsNone(net.get_json(self.url, "Stock"))
        self.assertIn("Stock request failed", self.output.getvalue())
        self.assertNotIn(TOKEN, self.output.getvalue())

    def test_no_request_without_wifi(self):
        self.wlan = FakeWlan(connects=False)
        self.assertIsNone(net.get_json(self.url, "Stock"))
        self.http_get.assert_not_called()


class StockTests(OfflineTestCase):
    def test_url_normalises_ticker(self):
        self.assertEqual(
            stockAPI.stock_url(" brk-b ", TOKEN),
            "https://api.tiingo.com/tiingo/daily/BRK-B/prices?token=" + TOKEN)

    def test_rejects_bad_tickers(self):
        for ticker in ("", "  ", "AA PL", "AAPL/../x", "AAPL?x=1", "\u00c9"):
            with self.subTest(ticker=ticker), self.assertRaisesRegex(ValueError, "STOCK_TICKER"):
                stockAPI.stock_url(ticker, TOKEN)

    def test_rejects_missing_or_placeholder_token_without_echoing_it(self):
        for token in ("", "(YOUR TOKEN GOES HERE)", "abc&x=1"):
            with self.subTest(token=token), self.assertRaises(ValueError) as caught:
                stockAPI.stock_url("AAPL", token)
            self.assertEqual(str(caught.exception), "TIINGO_TOKEN is missing or invalid")

    def test_parses_change_and_prices(self):
        self.reply([PRICE])
        stock = stockAPI.get_stock_change("url")
        self.assertAlmostEqual(stock["percent"], 3.5)
        self.assertEqual(stock["data"], "Close: 103.50 Open: 100.00 High: 104.25 Low: 99.00")

    def test_unusable_replies_return_none(self):
        no_open = {name: value for name, value in PRICE.items() if name != "adjOpen"}
        for body in ([], None, {"detail": "Not found."}, [no_open], [dict(PRICE, adjOpen=0)],
                     [dict(PRICE, adjClose=None)], [dict(PRICE, high=None)], [dict(PRICE, low="x")]):
            with self.subTest(body=body):
                self.reply(body)
                self.assertIsNone(stockAPI.get_stock_change("url"))


class WeatherTests(OfflineTestCase):
    def test_coordinates_are_validated(self):
        self.assertIn("latitude=-90.0000&longitude=180.0000&", weatherAPI.weather_url("-90", "180"))
        for latitude, longitude in (("90.1", "0"), ("0", "-180.1"), ("north", "0"), ("nan", "0"), ("0", "")):
            with self.subTest(latitude=latitude, longitude=longitude), self.assertRaises(ValueError):
                weatherAPI.weather_url(latitude, longitude)

    def test_parses_readings_and_converts_snow_to_cm(self):
        self.reply(FORECAST)
        self.assertEqual(weatherAPI.weather_stats(), {
            "stat": "Rain: 0.2 mm, Showers: 0.0 mm, Snow depth: 7.0 cm, Cloud Cover: 75%",
            "temp": [17.6]})
        self.assertIn("latitude=51.0804&longitude=-114.1319&", self.http_get.call_args.args[0])

    def test_every_call_fetches_fresh_data(self):
        self.reply(FORECAST)
        weatherAPI.weather_stats()
        self.reply({"hourly": {"temperature_2m": [-3]}})
        self.assertEqual(weatherAPI.weather_stats()["temp"], [-3])

    def test_missing_secondary_readings_are_marked(self):
        self.reply({"hourly": {"temperature_2m": [0], "rain": [], "snow_depth": [None], "cloud_cover": [0]}})
        self.assertEqual(
            weatherAPI.weather_stats()["stat"],
            "Rain: n/a mm, Showers: n/a mm, Snow depth: n/a cm, Cloud Cover: 0%")

    def test_replies_without_temperature_return_none(self):
        for body in ({}, [], None, {"hourly": None}, {"hourly": {"temperature_2m": []}},
                     {"hourly": {"temperature_2m": [None]}}, {"hourly": {"temperature_2m": ["x"]}}):
            with self.subTest(body=body):
                self.reply(body)
                self.assertIsNone(weatherAPI.weather_stats())


class PercentageDisplayTests(OfflineTestCase):
    def shown(self, percent):
        with mock.patch.object(stock_led, "display_pair") as pair:
            stock_led.display_percentage_difference(None, percent)
        colors = {call.args[3] for call in pair.call_args_list}
        self.assertEqual(len(colors), 1)
        return [call.args[1] + call.args[2] for call in pair.call_args_list], colors.pop()

    def test_digits_and_color(self):
        red, green = (255, 0, 0), (0, 255, 0)
        for percent, digits, color in (
            (0, ["0.", "00"], green), (0.05, ["0.", "05"], green), (0.5, ["0.", "50"], green),
            (3.47, ["3.", "47"], green), (-5.25, ["5.", "25"], red), (12.3, ["12", "30"], green),
            (-250, ["99", "99"], red), (0.999, ["1.", "00"], green),
        ):
            with self.subTest(percent=percent):
                self.assertEqual(self.shown(percent), (digits, color))

    def test_each_frame_replaces_the_previous_one(self):
        strip = FakeNeopixel(30)
        stock_led.display_percentage_difference(strip, 1.11)
        lit = [{i for i, color in enumerate(frame) if color != (0, 0, 0)} for frame in strip.frames]
        self.assertEqual(lit, [{9, 15, 16, 25, 26}, {0, 1, 10, 11, 15, 16, 25, 26}])


class MainTests(OfflineTestCase):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(main, "lcd", FakeLcd()))
        self.enterContext(mock.patch.object(main, "latest_temp", None))
        self.enterContext(mock.patch.object(main, "current_mode", "stocks"))

    def lcd_text(self):
        lines = main.lcd.lines
        self.assertTrue(all(len(line) == 16 for line in lines))
        return (lines[0] + "".join(line[-1] for line in lines[1:])).rstrip()

    def test_stocks_scroll_with_one_request(self):
        self.reply([PRICE])
        main.show_stocks()
        self.assertEqual(self.lcd_text(), "2026-01-02 Close: 103.50 Open: 100.00 High: 104.25 Low: 99.00")
        self.http_get.assert_called_once()

    def test_weather_scrolls(self):
        self.reply(FORECAST)
        main.show_weather()
        self.assertEqual(self.lcd_text(), "2026-01-02 Temp: 18C")

    def test_failures_show_a_message_and_clear_the_leds(self):
        for show, message in ((main.show_stocks, "Stock data unavailable"),
                              (main.show_weather, "Weather data unavailable")):
            with self.subTest(message=message):
                main.lcd.lines.clear()
                main.neopixel.fill((1, 1, 1))
                self.http_get.side_effect = OSError(110)
                show()
                self.assertEqual(self.lcd_text(), message)
                self.assertEqual(set(main.neopixel.frames[-1]), {(0, 0, 0)})

    def test_configuration_errors_are_shown(self):
        os.environ.update(TIINGO_TOKEN="", WEATHER_LATITUDE="100")
        main.show_stocks()
        self.assertEqual(self.lcd_text(), "Check stock/WiFi settings in .env")
        main.lcd.lines.clear()
        main.show_weather()
        self.assertEqual(self.lcd_text(), "Check weather/WiFi settings in .env")

    def test_servo_returns_to_the_temperature_after_showing_stocks(self):
        self.http_get.side_effect = lambda url, timeout: FakeResponse(
            FORECAST if "open-meteo" in url else [PRICE])
        main.toggle_display()
        self.assertEqual(servo.my_servo.current_angle, 120)
        main.toggle_display()
        self.assertEqual(servo.my_servo.current_angle, 0)
        with mock.patch.object(servo.my_servo, "_Servo__motor") as motor:
            main.toggle_display()
        self.assertEqual(motor.duty_u16.call_args.args[0], servo.my_servo._Servo__angle_to_u16_duty(120))

    def test_one_press_toggles_once(self):
        class Stop(Exception):
            pass

        with mock.patch.object(main, "button") as button, mock.patch.object(main, "toggle_display") as toggle:
            button.value.side_effect = [0, 0, 1, 1, 1, 0, 1, Stop]
            with self.assertRaises(Stop):
                main.main()
        self.assertEqual(toggle.call_count, 2)


if __name__ == "__main__":
    unittest.main()
