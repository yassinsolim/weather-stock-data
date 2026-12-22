# Settings come from environment variables where the platform has them, then from
# a ".env" file next to main.py (the Pico has no environment variables).
# See .env.example for the available names.
import os

ENV_FILE = ".env"


def parse_env(text):
    values = {}
    for line in text.lstrip("\ufeff").split("\n"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        # Only the first "=" separates: Wi-Fi passwords may contain "=" or "#".
        name, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[name.strip()] = value
    return values


def read_env_file(path=ENV_FILE):
    try:
        with open(path, encoding="utf-8") as env_file:
            return parse_env(env_file.read())
    except OSError:
        return {}


def get(name, default=""):
    getenv = getattr(os, "getenv", None)
    value = getenv(name) if getenv else None
    return value or read_env_file().get(name) or default
