import serial
import time

PORT = "/dev/ttyUSB0"          # til test på Windows. På Pi'en: "/dev/ttyUSB0"
BAUD = 115200

esp = None


def forbind():
    # Åbner porten første gang, den skal bruges
    global esp
    if esp is None:
        esp = serial.Serial(PORT, BAUD, timeout=10)
        time.sleep(2)              # ESP32 genstarter, når porten åbnes
        esp.reset_input_buffer()   # smid opstartsbeskeder væk
    return esp


def send_kommando(kommando):
    # Sender en kommando og returnerer svaret som tekst
    global esp
    try:
        forbindelse = forbind()
        forbindelse.write((kommando + "\r\n").encode())
        return forbindelse.readline().decode().strip()
    except serial.SerialException:
        esp = None                 # prøv at forbinde igen næste gang
        return ""


def ping():
    return send_kommando("PING") == "PONG"


def udlever():
    return send_kommando("UDLEVER") == "OK"