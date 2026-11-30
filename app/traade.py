"""Baggrundstråd: spørger ESP32 nr. 1 om den lever, så helbredstjekket kan se det."""
import threading
import time

from app import uart
from app.db import marker_set


def ping_loop(interval_sek):
    """Sender PING over UART og gemmer, hvornår ESP32 nr. 1 sidst svarede."""
    while True:
        try:
            if uart.ping():
                marker_set("esp32_1", "esp32_1")
            else:
                print("ESP32 nr. 1 svarede ikke på PING")
        except Exception as fejl:
            # Tråden må aldrig stoppe ved en fejl. Den skriver fejlen og prøver igen
            print("Fejl i ping tråden:", fejl)

        time.sleep(interval_sek)


def start_ping_traad(interval_sek=300):
    """Starter ping tråden. daemon=True betyder, at den stopper sammen med serveren."""
    traad = threading.Thread(target=ping_loop, args=(interval_sek,), daemon=True)
    traad.start()
    return traad
