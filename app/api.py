
"""Webserver for Røgfri boksen."""

from datetime import date, timedelta
from functools import wraps

from apiflask import APIFlask
from flask import render_template, request, jsonify, g, abort

from app.db import (
    get_plans,
    get_events,
    get_user_by_token,
    get_user_by_username,
    create_plan,
    give_consent,
    revoke_consent,
    has_consent,
    get_consented_users
)

from app.plan import get_user_daily_status


app = APIFlask(
    __name__,
    title="Røgfri API",
    version="1.0"
)


# Kontrollerer brugerens Bearer token og rolle
def require_roles(*allowed_roles):

    def decorator(function):

        @wraps(function)
        def wrapper(*args, **kwargs):

            authorization = request.headers.get("Authorization")

            if not authorization:
                abort(401, description="Token mangler.")

            parts = authorization.split()

            if len(parts) != 2 or parts[0].lower() != "bearer":
                abort(401, description="Ugyldigt tokenformat.")

            user = get_user_by_token(parts[1])

            if user is None:
                abort(401, description="Ugyldigt token.")

            if user[2] not in allowed_roles:
                abort(403, description="Du har ikke adgang.")

            g.current_user = user

            return function(*args, **kwargs)

        return wrapper

    return decorator


# Forside
@app.get("/")
@app.doc(hide=True)
def forside():
    return render_template("index.html")


# Vis oplysninger om den indloggede bruger
@app.get("/api/me")
@require_roles("user", "contact", "device")
def get_current_user():

    user = g.current_user

    return jsonify({
        "id": user[0],
        "username": user[1],
        "role": user[2]
    })


# Hent egne nedtrapningsplaner
@app.get("/api/my-plans")
@require_roles("user")
def my_plans():

    user = g.current_user
    plans = get_plans(user[0])

    result = []

    for plan in plans:
        result.append({
            "id": plan[0],
            "user_id": plan[1],
            "daily_limit": plan[2],
            "start_date": plan[3].isoformat(),
            "quit_date": plan[4].isoformat()
        })

    return jsonify(result)


# Opret en ny nedtrapningsplan
@app.post("/api/my-plans")
@require_roles("user")
def create_my_plan():

    user = g.current_user
    data = request.get_json(silent=True)

    if not data:
        return jsonify({
            "error": "Der mangler data til planen."
        }), 400

    daily_limit = data.get("daily_limit")
    start_date_value = data.get("start_date")
    quit_date_value = data.get("quit_date")

    if (
        not isinstance(daily_limit, int)
        or isinstance(daily_limit, bool)
        or daily_limit < 0
    ):
        return jsonify({
            "error": "Det daglige antal skal være et heltal på mindst 0."
        }), 400

    try:
        start_date = date.fromisoformat(start_date_value)
        quit_date = date.fromisoformat(quit_date_value)

    except (TypeError, ValueError):
        return jsonify({
            "error": "Datoerne er ugyldige."
        }), 400

    if quit_date <= start_date:
        return jsonify({
            "error": "Stopdatoen skal være efter startdatoen."
        }), 400

    try:
        plan_id = create_plan(
            user[0],
            daily_limit,
            start_date,
            quit_date
        )

    except Exception:
        app.logger.exception("Kunne ikke oprette nedtrapningsplan.")
        return jsonify({
            "error": "Planen kunne ikke gemmes."
        }), 500

    return jsonify({
        "message": "Din nedtrapningsplan er oprettet.",
        "plan_id": plan_id,
        "daily_limit": daily_limit,
        "start_date": start_date.isoformat(),
        "quit_date": quit_date.isoformat()
    }), 201


# Brugeren giver samtykke til en kontaktperson
@app.post("/api/my-consent")
@require_roles("user")
def create_my_consent():

    user = g.current_user
    data = request.get_json(silent=True)

    if not data:
        return jsonify({"error": "Der mangler data."}), 400

    contact_username = data.get("contact_username")

    if not isinstance(contact_username, str) or not contact_username.strip():
        return jsonify({
            "error": "Indtast kontaktpersonens brugernavn."
        }), 400

    contact_username = contact_username.strip()

    contact = get_user_by_username(contact_username)

    if contact is None or contact[2] != "contact":
        return jsonify({
            "error": "Brugeren findes ikke som kontaktperson."
        }), 404

    try:
        give_consent(user[0], contact_username)

    except Exception:
        app.logger.exception("Kunne ikke gemme samtykke.")
        return jsonify({
            "error": "Samtykket kunne ikke gemmes."
        }), 500

    return jsonify({
        "message": "Du har givet kontaktpersonen adgang."
    }), 200


# Brugeren trækker samtykke tilbage
@app.delete("/api/my-consent")
@require_roles("user")
def delete_my_consent():

    user = g.current_user
    data = request.get_json(silent=True)

    if not data:
        return jsonify({"error": "Der mangler data."}), 400

    contact_username = data.get("contact_username")

    if not isinstance(contact_username, str) or not contact_username.strip():
        return jsonify({
            "error": "Indtast kontaktpersonens brugernavn."
        }), 400

    contact_username = contact_username.strip()

    try:
        revoke_consent(user[0], contact_username)

    except Exception:
        app.logger.exception("Kunne ikke trække samtykke tilbage.")
        return jsonify({
            "error": "Samtykket kunne ikke trækkes tilbage."
        }), 500

    return jsonify({
        "message": "Kontaktpersonens adgang er fjernet."
    }), 200


# Kontaktpersonen ser listen over brugere med samtykke
@app.get("/api/contact-users")
@require_roles("contact")
def contact_users():

    contact = g.current_user
    users = get_consented_users(contact[1])

    result = []

    for user in users:
        result.append({
            "id": user[0],
            "username": user[1]
        })

    return jsonify(result)


# Kontaktpersonen ser en brugers forbrug og plan
@app.get("/api/contact-users/<int:user_id>/dashboard")
@require_roles("contact")
def contact_user_dashboard(user_id):

    contact = g.current_user

    # Kontroller at brugeren har givet samtykke
    if not has_consent(user_id, contact[1]):
        abort(403, description="Du har ikke samtykke til at se denne bruger.")

    plans = get_plans(user_id)
    events = get_events(user_id)

    today = date.today()
    dates = [
        today - timedelta(days=i)
        for i in range(6, -1, -1)
    ]

    labels = []
    consumption = []
    daily_limits = []

    for current_date in dates:

        count = sum(
            1
            for event in events
            if event[2] == "cigarette_dispensed"
            and event[3].date() == current_date
        )

        # Find den plan, der gælder på den pågældende dato
        active_plan = None

        for plan in plans:
            if plan[3] <= current_date <= plan[4]:
                active_plan = plan

        labels.append(current_date.strftime("%d/%m"))
        consumption.append(count)

        if active_plan is None:
            daily_limits.append(None)
        else:
            daily_limits.append(active_plan[2])

    return jsonify({
        "user_id": user_id,
        "dates": labels,
        "consumption": consumption,
        "daily_limits": daily_limits,
        "plans": [
            {
                "daily_limit": plan[2],
                "start_date": plan[3].isoformat(),
                "quit_date": plan[4].isoformat()
            }
            for plan in plans
        ]
    })


# Hent brugerens daglige status og data til diagrammet
@app.get("/api/my-dashboard")
@require_roles("user")
def my_dashboard():

    user = g.current_user
    user_id = user[0]

    try:
        daily_status = get_user_daily_status(user_id)

    except ValueError:
        return jsonify({
            "username": user[1],
            "daily_status": None,
            "chart": {
                "dates": [],
                "consumption": [],
                "daily_limits": []
            }
        })

    events = get_events(user_id)

    today = date.today()

    dates = [
        today - timedelta(days=i)
        for i in range(6, -1, -1)
    ]

    labels = []
    actual_consumption = []
    daily_limits = []

    daily_limit = daily_status["daily_limit"]

    for current_date in dates:

        count = sum(
            1
            for event in events
            if event[2] == "cigarette_dispensed"
            and event[3].date() == current_date
        )

        labels.append(current_date.strftime("%d/%m"))
        actual_consumption.append(count)
        daily_limits.append(daily_limit)

    return jsonify({
        "username": user[1],
        "daily_status": daily_status,
        "chart": {
            "dates": labels,
            "consumption": actual_consumption,
            "daily_limits": daily_limits
        }
    })
