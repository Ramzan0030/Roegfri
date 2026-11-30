"""Opretter en enhed (ESP32) med en ejer.

Kør på Pi'en fra projektmappen:
    python3 -m app.opret_enhed boks1 ramzan

Tokenet vises kun én gang. Det skal i ESP32'ens secrets.py og aldrig i Git.
Køres scriptet igen for samme enhed, får den et nyt token, og det gamle holder op med at virke.
"""
import sys

from app.db import create_user_with_token, get_user_by_username, run


def opret_enhed(navn, ejer_navn):
    ejer = get_user_by_username(ejer_navn)

    if ejer is None or ejer[2] != "user":
        raise ValueError("Ejeren findes ikke som bruger.")

    enhed_id, token = create_user_with_token(navn, "device")
    run("UPDATE users SET owner_id = %s WHERE id = %s;", (ejer[0], enhed_id))

    return token


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Brug: python3 -m app.opret_enhed <enhed> <ejer>")

    try:
        token = opret_enhed(sys.argv[1], sys.argv[2])
    except ValueError as fejl:
        sys.exit(str(fejl))

    print("Enhed", sys.argv[1], "oprettet med ejer", sys.argv[2])
    print("Token (gem det i secrets.py, det vises kun nu):", token)
