# Wi-Fi connection and JSON-over-HTTP helper shared by stockAPI and weatherAPI.
import time
import network
import urequests

import config

WIFI_TIMEOUT_S = 30
HTTP_TIMEOUT_S = 10


def connect(timeout_s=WIFI_TIMEOUT_S):
    # Returns True once connected, False on timeout.
    # Raises ValueError when no network is configured.
    wlan = network.WLAN(network.STA_IF)
    if wlan.isconnected():
        return True

    ssid = config.get("WIFI_SSID")
    if not ssid:
        raise ValueError("WIFI_SSID is not set")
    password = config.get("WIFI_PASSWORD")

    wlan.active(True)
    if password:
        wlan.connect(ssid, password)
    else:
        wlan.connect(ssid)  # Open network

    for _ in range(timeout_s):
        if wlan.isconnected():
            print("Connected.")
            return True
        print("Waiting for connection...")
        time.sleep(1)
    return wlan.isconnected()


def get_json(url, label):
    # Returns the decoded body, or None after logging why there is none.
    # Logs use the label, never the URL: the stock URL contains the API token.
    if not connect():
        print(label, "request skipped: no Wi-Fi connection")
        return None

    response = None
    try:
        response = urequests.get(url, timeout=HTTP_TIMEOUT_S)
        if response.status_code != 200:
            print(label, "request failed, status code:", response.status_code)
            return None
        return response.json()
    # urequests raises IndexError on an empty reply and NotImplementedError on
    # some redirects; ValueError covers invalid JSON.
    except (OSError, ValueError, IndexError, NotImplementedError) as error:
        print(label, "request failed:", type(error).__name__)
        return None
    finally:
        if response is not None:
            response.close()  # The Pico has very few sockets
