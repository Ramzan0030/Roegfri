"""Starter Røgfri systemet."""
import os

from app.api import app

# Certifikat og nøgle til HTTPS. Laves på Pi'en med openssl og kommer aldrig i Git
CERT = "certs/cert.pem"
KEY = "certs/key.pem"

if os.path.exists(CERT) and os.path.exists(KEY):
    # HTTPS: al trafik krypteres, og login cookien sendes kun over HTTPS
    app.config["SESSION_COOKIE_SECURE"] = True
    ssl = (CERT, KEY)
    print("Kører med HTTPS")
else:
    ssl = None
    print("ADVARSEL: ingen certifikat i certs/, kører uden HTTPS")

# host 0.0.0.0 = siden kan nås fra andre enheder på netværket
# debug=False = Flask starter kun én gang, så UART porten kun åbnes én gang
app.run(host="0.0.0.0", port=5000, debug=False, ssl_context=ssl)
