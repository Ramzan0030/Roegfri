"""Starter Røgfri systemet."""
import os
import ssl

from app.api import app
from app.traade import start_ping_traad

# Certifikat og nøgle til HTTPS. Laves på Pi'en med openssl og kommer aldrig i Git
CERT = "certs/cert.pem"
KEY = "certs/key.pem"


class TLSKontekst(ssl.SSLContext):
    """HTTPS håndtrykket laves i den tråd, der håndterer forespørgslen, ikke i serverens hovedtråd.

    Ellers kan én klient, der åbner en forbindelse uden at sende noget (fx en browser, der
    forbinder på forhånd), låse hele serveren.
    """

    def wrap_socket(self, sock, server_side=False, **kwargs):
        kwargs["do_handshake_on_connect"] = False
        return super().wrap_socket(sock, server_side=server_side, **kwargs)


if os.path.exists(CERT) and os.path.exists(KEY):
    # HTTPS: al trafik krypteres, og login cookien sendes kun over HTTPS
    tls = TLSKontekst(ssl.PROTOCOL_TLS_SERVER)
    tls.minimum_version = ssl.TLSVersion.TLSv1_2
    tls.load_cert_chain(CERT, KEY)
    app.config["SESSION_COOKIE_SECURE"] = True
    print("Kører med HTTPS")
else:
    tls = None
    print("ADVARSEL: ingen certifikat i certs/, kører uden HTTPS")

# Spørger ESP32 nr. 1 hvert 5. minut, om den lever
start_ping_traad(300)

# host 0.0.0.0 = siden kan nås fra andre enheder på netværket
# debug=False = Flask starter kun én gang, så UART porten kun åbnes én gang
# threaded=True = hver forespørgsel får sin egen tråd
app.run(host="0.0.0.0", port=5000, debug=False, threaded=True, ssl_context=tls)
