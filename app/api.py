
"""Webserver for Røgfri."""

import math
import os
import secrets
import threading
from datetime import date, timedelta

from apiflask import APIFlask
from flask import render_template, request, redirect, session, flash, jsonify, abort

from app import uart
from app.regex import valid_token
from app.plan import dagens_graense, get_user_daily_status
from app.db import (
    get_user_by_token,
    get_user_by_username,
    create_plan,
    get_plans,
    create_event,
    get_daily_consumption_counts,
    get_days_over_daily_limit,
    give_consent,
    revoke_consent,
    has_consent,
    get_consented_users,
    get_owner,
    marker_set
)


app = APIFlask(__name__, title="Røgfri API", version="1.0")
# Uden SECRET_KEY laves en tilfældig nøgle (så logger alle ud, når serveren genstarter)
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)

# Kun én udlevering ad gangen, så to hurtige klik ikke giver to cigaretter over grænsen
udlever_laas = threading.Lock()

# Login cookien kan ikke læses af JavaScript og sendes ikke med fra andre sider
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


def get_status(user_id):
    try:
        return get_user_daily_status(user_id)
    except ValueError:
        return None


def chart_data(user_id):
    plans = get_plans(user_id)

    start_day = date.today() - timedelta(days=6)
    end_day = date.today()

    # GROUP BY henter det samlede forbrug pr. dag fra databasen
    daily_counts = dict(
        get_daily_consumption_counts(user_id, start_day, end_day)
    )

    # HAVING finder dage, hvor forbruget overstiger dagsgrænsen
    over_limit_days = {
        row[0]
        for row in get_days_over_daily_limit(user_id, start_day, end_day)
    }

    days = []

    for i in range(6, -1, -1):
        day = date.today() - timedelta(days=i)

        count = daily_counts.get(day, 0)

        limit = None
        for plan in plans:
            if plan[3] <= day <= plan[4]:
                limit = dagens_graense(plan[2], plan[3], plan[4], day)

        days.append({
            "date": day.strftime("%d/%m"),
            "consumption": count,
            "daily_limit": limit,
            "over_limit": day in over_limit_days
        })

    return days


def chart_bars(days):
    """Regner koordinater til grafen, så den kan tegnes som SVG i HTML uden ekstra biblioteker.

    Tegnefladen er 800 x 400. Selve grafen går fra x=60 til x=780 og fra y=40 (top) til y=340 (bund).
    """
    if not days:
        return None

    left, right, top, bottom = 60, 780, 40, 340
    height = bottom - top

    # Den højeste værdi (forbrug eller grænse) bestemmer y-aksen
    values = [1]
    for day in days:
        values.append(day["consumption"])
        if day["daily_limit"] is not None:
            values.append(day["daily_limit"])

    step = max(1, math.ceil(max(values) / 5))
    y_max = step * math.ceil(max(values) / step)

    def y_pos(value):
        return round(bottom - value / y_max * height, 1)

    # Linjer og tal på y-aksen
    ticks = []
    for value in range(0, y_max + 1, step):
        ticks.append({"value": value, "y": y_pos(value)})

    # Én søjle pr. dag
    slot = (right - left) / len(days)
    bar_width = round(slot * 0.6, 1)
    bars = []
    limit_points = []

    for i, day in enumerate(days):
        center = round(left + slot * i + slot / 2, 1)
        limit = day["daily_limit"]

        bars.append({
            "date": day["date"],
            "consumption": day["consumption"],
            "x": round(center - bar_width / 2, 1),
            "y": y_pos(day["consumption"]),
            "width": bar_width,
            "height": round(bottom - y_pos(day["consumption"]), 1),
            "center": center,
            "over": limit is not None and day["consumption"] > limit
        })

        if limit is not None:
            limit_points.append({"x": center, "y": y_pos(limit)})

    return {
        "bars": bars,
        "ticks": ticks,
        "limit_points": limit_points,
        "limit_line": " ".join(f"{p['x']},{p['y']}" for p in limit_points)
    }


def login_required(role):
    if session.get("role") != role:
        abort(403, description="Du har ikke adgang til denne side.")

    return session["user_id"], session["username"]


def check_token(*roles):
    token = request.headers.get("Authorization", "").replace("Bearer ", "")

    if not valid_token(token):
        abort(401, description="Ugyldigt eller manglende token.")

    user = get_user_by_token(token)

    if user is None:
        abort(401, description="Ugyldigt eller manglende token.")

    if user[2] not in roles:
        abort(403, description="Du har ikke adgang.")

    return user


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
    days = chart_data(user_id)

    return render_template(
        "bruger.html",
        username=username,
        status=get_status(user_id),
        chart=chart_bars(days)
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
        flash(
            "Antal skal være mindst 0, og stopdatoen efter startdatoen.",
            "error"
        )
        return redirect("/bruger")

    create_plan(user_id, daily_limit, start_date, quit_date)

    flash("Din nedtrapningsplan er oprettet.", "success")
    return redirect("/bruger")


@app.post("/bruger/udlever")
@app.doc(hide=True)
def bruger_udlever():
    user_id, username = login_required("user")

    with udlever_laas:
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
            abort(
                403,
                description="Du har ikke samtykke til at se denne bruger."
            )

        days = chart_data(user_id)

    return render_template(
        "kontakt.html",
        username=contact_username,
        users=get_consented_users(contact_username),
        selected=user_id,
        days=days,
        chart=chart_bars(days)
    )


@app.get("/api/me")
def api_me():
    user = check_token("user", "contact", "device")

    return jsonify({
        "id": user[0],
        "username": user[1],
        "role": user[2]
    })


@app.get("/api/my-dashboard")
def api_my_dashboard():
    user = check_token("user")

    return jsonify({
        "daily_status": get_status(user[0]),
        "chart": chart_data(user[0])
    })


@app.post("/api/door-opened")
def api_door_opened():
    # Enheden sender ikke selv user_id. Serveren finder ejeren ud fra tokenet,
    # så en enhed kun kan melde snyd for den boks, den sidder i.
    device = check_token("device")
    owner = get_owner(device[0])

    if owner is None:
        return jsonify({"error": "Enheden har ingen ejer."}), 400

    create_event(owner, "door_opened")
    marker_set("esp32_2", "esp32_2")

    return jsonify({"message": "Hændelsen er gemt."}), 201


@app.post("/api/heartbeat")
def api_heartbeat():
    # Livstegn fra ESP32 nr. 2, så helbredstjekket kan se, at den lever
    check_token("device")
    marker_set("esp32_2", "esp32_2")

    return jsonify({"message": "OK"}), 200
