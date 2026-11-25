"""Webserver for Røgfri boksen.

Del 1: Hjemmesiden (HTML formularer, login gemmes i session)
Del 2: API'et (JSON, Bearer token og roller: user, contact, device)
"""

import os
from datetime import date, timedelta

from apiflask import APIFlask
from flask import render_template, request, redirect, session, flash, jsonify, abort

from app import uart
from app.plan import get_user_daily_status
from app.db import (
    get_user_by_token,
    get_user_by_username,
    create_plan,
    get_plans,
    create_event,
    get_events,
    give_consent,
    revoke_consent,
    has_consent,
    get_consented_users
)


app = APIFlask(__name__, title="Røgfri API", version="1.0")
app.secret_key = os.getenv("SECRET_KEY", "skift_denne_noegle")   # bruges til at signere session cookien


# Hjælpefunktioner

def get_status(user_id):
    # Dagens status, eller None hvis brugeren ikke har en aktiv plan
    try:
        return get_user_daily_status(user_id)
    except ValueError:
        return None


def chart_data(user_id):
    # Forbrug og daglig grænse for de sidste 7 dage
    plans = get_plans(user_id)
    events = get_events(user_id)
    days = []

    for i in range(6, -1, -1):
        day = date.today() - timedelta(days=i)

        count = 0
        for event in events:
            if event[2] == "cigarette_dispensed" and event[3].date() == day:
                count += 1

        limit = None
        for plan in plans:
            if plan[3] <= day <= plan[4]:
                limit = plan[2]

        days.append({"date": day.strftime("%d/%m"), "consumption": count, "daily_limit": limit})

    return days


def login_required(role):
    # Hjemmesiden: henter den indloggede bruger fra session og tjekker rollen
    if session.get("role") != role:
        abort(403, description="Du har ikke adgang til denne side.")
    return session["user_id"], session["username"]


def check_token(*roles):
    # API'et: finder brugeren ud fra Bearer token og tjekker rollen
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    user = get_user_by_token(token)

    if user is None:
        abort(401, description="Ugyldigt eller manglende token.")

    if user[2] not in roles:
        abort(403, description="Du har ikke adgang.")

    return user   # (id, username, role)


# DEL 1: HJEMMESIDEN

@app.get("/")
@app.doc(hide=True)
def forside():
    if session.get("role") == "user":
        return redirect("/bruger")
    if session.get("role") == "contact":
        return redirect("/kontakt")
    return render_template("login.html")


@app.post("/login")
@app.doc(hide=True)
def login():
    user = get_user_by_token(request.form["token"].strip())

    if user is None or user[2] == "device":
        flash("Forkert token.", "error")
        return redirect("/")

    session["user_id"] = user[0]
    session["username"] = user[1]
    session["role"] = user[2]
    return redirect("/")


@app.post("/logout")
@app.doc(hide=True)
def logout():
    session.clear()
    return redirect("/")


@app.get("/bruger")
@app.doc(hide=True)
def bruger():
    user_id, username = login_required("user")
    return render_template(
        "bruger.html",
        username=username,
        status=get_status(user_id),
        days=chart_data(user_id)
    )


@app.post("/bruger/plan")
@app.doc(hide=True)
def bruger_plan():
    user_id, username = login_required("user")

    try:
        daily_limit = int(request.form["daily_limit"])
        start_date = date.fromisoformat(request.form["start_date"])
        quit_date = date.fromisoformat(request.form["quit_date"])
    except (KeyError, ValueError):
        flash("Udfyld antal og datoer korrekt.", "error")
        return redirect("/bruger")

    if daily_limit < 0 or quit_date <= start_date:
        flash("Antal skal være mindst 0, og stopdatoen efter startdatoen.", "error")
        return redirect("/bruger")

    create_plan(user_id, daily_limit, start_date, quit_date)
    flash("Din nedtrapningsplan er oprettet.", "success")
    return redirect("/bruger")


@app.post("/bruger/udlever")
@app.doc(hide=True)
def bruger_udlever():
    user_id, username = login_required("user")
    status = get_status(user_id)

    if status is None:
        flash("Du har ingen aktiv nedtrapningsplan i dag.", "error")
    elif status["remaining"] <= 0:
        flash("Du har nået din grænse for i dag.", "error")
    elif not uart.udlever():
        flash("Boksen kunne ikke udlevere en cigaret.", "error")
    else:
        create_event(user_id, "cigarette_dispensed")
        flash("Cigaretten er udleveret.", "success")

    return redirect("/bruger")


@app.post("/bruger/samtykke")
@app.doc(hide=True)
def bruger_samtykke():
    user_id, username = login_required("user")
    contact_username = request.form["contact_username"].strip()

    if request.form["handling"] == "fjern":
        revoke_consent(user_id, contact_username)
        flash("Kontaktpersonens adgang er fjernet.", "success")
        return redirect("/bruger")

    contact = get_user_by_username(contact_username)

    if contact is None or contact[2] != "contact":
        flash("Brugeren findes ikke som kontaktperson.", "error")
    else:
        give_consent(user_id, contact_username)
        flash("Du har givet kontaktpersonen adgang.", "success")

    return redirect("/bruger")


@app.get("/kontakt")
@app.get("/kontakt/<int:user_id>")
@app.doc(hide=True)
def kontakt(user_id=None):
    contact_id, contact_username = login_required("contact")
    days = None

    if user_id is not None:
        if not has_consent(user_id, contact_username):
            abort(403, description="Du har ikke samtykke til at se denne bruger.")
        days = chart_data(user_id)

    return render_template(
        "kontakt.html",
        username=contact_username,
        users=get_consented_users(contact_username),
        selected=user_id,
        days=days
    )


# DEL 2: API'ET (JSON med Bearer token)

@app.get("/api/me")
def api_me():
    user = check_token("user", "contact", "device")
    return jsonify({"id": user[0], "username": user[1], "role": user[2]})


@app.get("/api/my-dashboard")
def api_my_dashboard():
    user = check_token("user")
    return jsonify({"daily_status": get_status(user[0]), "chart": chart_data(user[0])})


@app.post("/api/door-opened")
def api_door_opened():
    # Kaldes af ESP32 nr. 2 (rollen device), når låget åbnes
    check_token("device")
    data = request.get_json(silent=True) or {}

    try:
        create_event(int(data["user_id"]), "door_opened")
    except (KeyError, ValueError):
        return jsonify({"error": "user_id mangler."}), 400

    return jsonify({"message": "Hændelsen er gemt."}), 201
