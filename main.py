import time
import machine
from machine import Pin, I2C
from neopixel import Neopixel
import config
from net import connect
from weatherAPI import weather_stats
from weather_led import display_temperature
from stockAPI import get_stock_change, stock_url
from stock_led import display_percentage_difference
from pico_i2c_lcd import I2cLcd
from servo import move_servo_if_in_range, my_servo

latest_temp = None

num_leds = 30  # 30 LEDs for the custom 7-segment display
state_machine_id = 0
data_pin = 28
neopixel = Neopixel(num_leds, state_machine_id, data_pin, "GRB")

neopixel.fill((0, 0, 0))
neopixel.show()

button = Pin(14, Pin.IN, Pin.PULL_DOWN)

I2C_ADDR     = 0x27
I2C_NUM_ROWS = 2
I2C_NUM_COLS = 16

sda = machine.Pin(2)
scl = machine.Pin(3) # NOTE: It is important you change this to match the SDA and SCL pins you are using.
i2c_controller = 1    # Also change this to match the controller you are using (Listed on the Raspberry Pi Pico W Pinout as "I2C0" or "I2C1")

i2c = I2C(i2c_controller, sda=sda, scl=scl, freq=400000)
lcd = I2cLcd(i2c, I2C_ADDR, I2C_NUM_ROWS, I2C_NUM_COLS)

# Global state to track the current display mode
current_mode = "stocks"  # Initial mode

def formatted_date():
    now = machine.RTC().datetime()
    return "{:04d}-{:02d}-{:02d}".format(now[0], now[1], now[2])

def scroll_text(text, delay=0.35):
    # Pad short text so it is shown and overwrites the previous line
    text = "{:<16}".format(text)
    for i in range(len(text) - 15):
        lcd.putstr(text[i:i+16])
        time.sleep(delay)
        lcd.move_to(0,0)

def show_stocks():
    neopixel.fill((0, 0, 0))
    neopixel.show()
    try:
        url = stock_url(config.get("STOCK_TICKER", "AAPL"), config.get("TIINGO_TOKEN"))
        stock = get_stock_change(url)
    except ValueError as error:
        print("Configuration error:", error)
        scroll_text("Check stock/WiFi settings in .env")
        return
    if stock is None:
        scroll_text("Stock data unavailable")
        return
    display_percentage_difference(neopixel, stock["percent"])
    scroll_text("{} {}".format(formatted_date(), stock["data"]))

def show_weather():
    global latest_temp
    neopixel.fill((0, 0, 0))
    neopixel.show()
    try:
        weather = weather_stats()
    except ValueError as error:
        print("Configuration error:", error)
        scroll_text("Check weather/WiFi settings in .env")
        return
    if weather is None:
        scroll_text("Weather data unavailable")
        return
    temperature = round(weather["temp"][0])  # Celsius
    latest_temp = temperature
    display_temperature(neopixel, temperature)
    move_servo_if_in_range(temperature)
    scroll_text("{} Temp: {}C".format(formatted_date(), temperature), 0.3)

def toggle_display():
    global current_mode
    if current_mode == "stocks":
        current_mode = "weather"
        if latest_temp is not None:  # Check if temperature is available
            # Use the latest temperature to move the servo
            my_servo.move(90)
        show_weather()
    else:
        current_mode = "stocks"
        my_servo.move(0)
        show_stocks()

def debounce_button(button):
    time.sleep(0.05)  # Short delay to debounce
    return button.value()

def main():
    try:
        if not connect():
            scroll_text("WiFi not connected")
    except ValueError as error:
        print("Configuration error:", error)
        scroll_text("Check WiFi settings in .env")

    last_button_state = button.value()
    while True:
        current_button_state = debounce_button(button)
        if current_button_state and not last_button_state:  # Button pressed
            toggle_display()
        last_button_state = current_button_state

if __name__ == "__main__":
    main()
