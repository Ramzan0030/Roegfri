from datetime import date

from app.db import get_daily_plan_data


def dagens_graense(start_graense, start_date, quit_date, dag):
    """Grænsen falder lige meget hver dag fra startgrænsen til 0 på stopdatoen."""
    dage_i_alt = (quit_date - start_date).days
    dage_tilbage = (quit_date - dag).days
    return round(start_graense * dage_tilbage / dage_i_alt)


def get_user_daily_status(user_id):
    """Beregner dagens status ud fra planen og dagens forbrug."""
    data = get_daily_plan_data(user_id)

    if data is None:
        raise ValueError("Brugeren har ingen aktiv nedtrapningsplan i dag.")

    start_graense, start_date, quit_date, consumed = data
    daily_limit = dagens_graense(start_graense, start_date, quit_date, date.today())

    return {
        "daily_limit": daily_limit,
        "consumed": consumed,
        "remaining": max(daily_limit - consumed, 0),
        "exceeded": consumed > daily_limit
    }
