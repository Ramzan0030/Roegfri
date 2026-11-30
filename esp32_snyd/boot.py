import network
import time

SSID = "roegfri_enheder"
PASSWORD = "123456789101112"

wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.ifconfig(("10.1.10.6", "255.255.255.248", "10.1.10.1", "10.1.10.1"))
wlan.connect(SSID, PASSWORD)

for i in range(20):
    if wlan.isconnected():
        break
    time.sleep(1)

print("Forbundet:", wlan.isconnected(), wlan.ifconfig())

# Resten af jeres kode (reed sensor, vibrationsmotor osv.) herunder