
import re


def valid_uart_message(message):
    pattern = r"PONG|OK|FEJL|0|1"
    return re.fullmatch(pattern, message) is not None


def valid_token(token):
    pattern = r"[A-Za-z0-9_-]{32,}"
    return re.fullmatch(pattern, token) is not None
