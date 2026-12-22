# Stock and Weather Display with 7-Segment LEDs

## Overview
This project uses a two-digit 7-segment LED display to show real-time stock numbers and weather data. Powered by a Raspberry Pi Pico and programmed in MicroPython, it fetches data from external APIs and visualizes it on a 7-segment LED display. The project includes a servo motor that adjusts based on temperature data, and an LCD display for additional information.

## Features
- **Real-Time Data Display:** Shows stock percentage changes and current weather temperature on a 7-segment LED display.
- **Servo Control:** Adjusts a servo motor position based on temperature readings.
- **LCD Screen:** Provides additional data display and scrolling text of current stock or weather information.
- **Button Toggle:** Allows users to switch between stock and weather displays with a button press.

## Prerequisites
Before running the project, ensure you have the following:
- Raspberry Pi Pico W (Wi-Fi is required)
- MicroPython for the Pico W, which includes `machine`, `network` and `urequests`
- Internet connection for API data
- A free [Tiingo](https://www.tiingo.com/) API token for stock prices (weather data from Open-Meteo needs no key)

## Hardware Setup
- **7-Segment Display:** 30 LEDs connected to GPIO pins via Neopixel.
- **Servo Motor:** Connected to GPIO pin 0.
- **LCD Display:** Connected via I2C with address `0x27`.
- **Button:** Connected to GPIO pin 14.

## Installation
1. **Clone or Download:** Clone this repository to your local machine.
2. **Connect Hardware:** Set up the 7-segment display, servo motor, LCD display, and button according to the hardware setup instructions.
3. **Configure:** Copy `.env.example` to `.env` and fill it in (see [Configuration](#configuration)).
4. **Upload Code:** Upload `main.py`, `.env`, and every `.py` file from `Required APIs` and `Required Libraries` to the root of the Pico. Do not keep the two folders: MicroPython would not find the modules inside them.

## Configuration
| Name | Required | Meaning |
| --- | --- | --- |
| `WIFI_SSID` | Yes | Wi-Fi network name |
| `WIFI_PASSWORD` | No | Leave empty for an open network |
| `TIINGO_TOKEN` | For stocks | Tiingo API token |
| `STOCK_TICKER` | No | Ticker to show, default `AAPL` |
| `WEATHER_LATITUDE`, `WEATHER_LONGITUDE` | No | Location in decimal degrees, default Calgary |

Where MicroPython or Python supports environment variables, they take priority over `.env`.

`.env` is ignored by git; never commit it. It is stored unencrypted on the Pico, so anyone with the board can read it. If a token is ever exposed, regenerate it on the Tiingo website.

**Upgrading:** Wi-Fi details and the token are no longer edited into `stockAPI.py`, `weatherAPI.py` and `main.py`. Move them to `.env`, and upload the new `config.py` and `net.py`.

## Code Description
- **Imports:**
  - Libraries for handling LEDs, servo, I2C communication, and data retrieval.
- **Initialization:**
  - Set up Neopixel LEDs, LCD display, and button.
- **Functions:**
  - `show_stocks()`: Fetches and displays stock percentage changes.
  - `show_weather()`: Fetches and displays current temperature, controls the servo motor.
  - `toggle_display()`: Switches between stock and weather displays.
  - `debounce_button()`: Ensures reliable button presses.

## How to Run
1. Connect your Raspberry Pi Pico to your computer.
3. Reset the Pico: MicroPython starts `main.py` automatically. In Thonny you can also open `main.py` and press Run.
4. Press the button to toggle between stock and weather displays.

If something fails, the LCD shows a short message (for example `Stock data unavailable`) and the serial console shows the reason. Press the button to try again.

## Tests
The tests run on a normal computer with Python 3.11 or newer and need no hardware, network, API key or extra packages:
```
python -m unittest discover -s tests -v
```

## Example Outputs
- **Stock Display:** Shows the percentage change on the 7-segment LED display (whole part first, then the two decimals; red means negative) and scrolls the latest prices on the LCD.
- **Weather Display:** Shows current temperature on the 7-segment LED display, updates the servo motor position based on temperature, and displays weather information on the LCD.

## Future Improvements
- Enhance API integration to provide more detailed stock and weather data.
- Implement more advanced servo control mechanisms based on additional environmental parameters.
- Add additional user interaction features, such as the ability to manually select different stock or weather metrics for display.

## License
This project is open-source and available under the [MIT License](LICENSE).
