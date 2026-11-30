"""Webserver for Røgfri."""

import os
import base64
from io import BytesIO
from datetime import date, timedelta

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from apiflask import APIFlask
from flask import render_template, request, redirect, session, flash, jsonify, abort

from app import uart
from app.regex import valid_token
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
    get_consented_users,
    get_owner,
    marker_set
)


app = APIFlask(__name__, title="Røgfri API", version="1.0")
app.secret_key = os.getenv("SECRET_KEY", "skift_denne_noegle")


def get_status(user_id):
    try:
        return get_user_daily_status(user_id)
    except ValueError:
        return None


def chart_data(user_id):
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

        days.append({
            "date": day.strftime("%d/%m"),
            "consumption": count,
            "daily_limit": limit
        })

    return days


def make_chart_image(days):
    """Laver et søjlediagram over forbrug og daglig grænse."""
    if not days:
        return None

    fig = Figure(figsize=(8, 4), dpi=120)
    ax = fig.subplots()

    dates = [day["date"] for day in days]
    consumption = [day["consumption"] for day in days]
    daily_limits = [day["daily_limit"] for day in days]
    positions = list(range(len(days)))

    colors = []

    for day in days:
        limit = day["daily_limit"]

        if limit is not None and day["consumption"] > limit:
            colors.append("#c0392b")
        else:
            colors.append("#26734d")

    ax.bar(
        positions,
        consumption,
        color=colors,
        label="Faktisk forbrug"
    )

    ax.plot(
        positions,
        daily_limits,
        color="#263b32",
        marker="o",
        linestyle="--",
        label="Daglig grænse"
    )

    ax.set_title("Cigaretforbrug de sidste 7 dage")
    ax.set_ylabel("Antal cigaretter")
    ax.set_xticks(positions)
    ax.set_xticklabels(dates)
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)
    ax.legend()

    fig.tight_layout()

    image = BytesIO()
    FigureCanvasAgg(fig).print_png(image)

    return base64.b64encode(image.getvalue()).decode("ascii")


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
        chart_image=make_chart_image(days)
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
        chart_image=make_chart_image(days) if days else None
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
