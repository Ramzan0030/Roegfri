import serial
import time
from app.regex import valid_uart_message

PORT = "/dev/ttyUSB0"
BAUD = 115200

esp = None


def forbind():
    global esp
    if esp is None:
        esp = serial.Serial(PORT, BAUD, timeout=10)
        time.sleep(2)
        esp.reset_input_buffer()
    return esp


def send_kommando(kommando):
    global esp
    try:
        forbindelse = forbind()
        forbindelse.write((kommando + "\r\n").encode())

        svar = forbindelse.readline().decode().strip()

        if valid_uart_message(svar):
            return svar

        return ""

    except serial.SerialException:
        esp = None
        return ""


def ping():
    return send_kommando("PING") == "PONG"


def udlever():
    return send_kommando("UDLEVER") == "OK"
