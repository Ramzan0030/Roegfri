from machine import Pin
import sys
import time

# Steppermotor via ULN2003
spoler = [Pin(14, Pin.OUT), Pin(27, Pin.OUT), Pin(26, Pin.OUT), Pin(25, Pin.OUT)]
sekvens = [
    [1,0,0,0], [1,1,0,0], [0,1,0,0], [0,1,1,0],
    [0,0,1,0], [0,0,1,1], [0,0,0,1], [1,0,0,1],
]

ir = Pin(32, Pin.IN)        # 0 = ser noget, 1 = ser intet

TRIN_PR_LOMME = 512         # 512 halvtrin = 45 grader = en lomme
MAX_FORSOEG = 3


def sluk_spoler():
    for spole in spoler:
        spole.value(0)


def drej_og_kig(trin):
    # Drejer motoren og returnerer True, hvis IR sensoren så noget undervejs
    set_noget = False
    for i in range(trin):
        for spole, vaerdi in zip(spoler, sekvens[i % 8]):
            spole.value(vaerdi)
        if ir.value() == 0:
            set_noget = True
        time.sleep_ms(2)
    sluk_spoler()
    return set_noget


def vent_paa_ir(ms):
    # Kigger efter en cigaret i et stykke tid efter drejningen
    start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), start) < ms:
        if ir.value() == 0:
            return True
        time.sleep_ms(5)
    return False


def udlever():
    # Closed loop: prøv op til 3 gange, indtil IR ser en cigaret
    for forsoeg in range(MAX_FORSOEG):
        if drej_og_kig(TRIN_PR_LOMME) or vent_paa_ir(1500):
            return True
    return False


sluk_spoler()

while True:
    linje = sys.stdin.readline().strip()    # vent på en kommando fra Pi'en
    if linje == "PING":
        print("PONG")
    elif linje == "UDLEVER":
        if udlever():
            print("OK")
        else:
            print("FEJL")
    elif linje == "IR":
        print(ir.value())   