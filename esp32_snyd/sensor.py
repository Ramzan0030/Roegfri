from machine import Pin
import time

vibration = Pin(13, Pin.OUT)             # vibrationsmotor via transistor
laage = Pin(4, Pin.IN, Pin.PULL_UP)      # reed kontakt: magnet ved = 0, magnet væk = 1

vibration.value(0)                       # start med motoren slukket
sidste = laage.value()
print("Klar. Start med magneten ved kontakten")

while True:
    nu = laage.value()
    if nu != sidste:                     # noget har ændret sig
        print("Kontakt:", nu)
        if nu == 1:                      # magneten er fjernet = låget er åbnet
            vibration.value(1)
            time.sleep(1)
            vibration.value(0)
    sidste = nu
    time.sleep_ms(50)