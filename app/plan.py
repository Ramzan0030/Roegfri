from app.db import get_daily_plan_data


def get_user_daily_status(user_id):
    """Beregner dagens status ud fra planen og dagens forbrug."""
    data = get_daily_plan_data(user_id)

    if data is None:
        raise ValueError("Brugeren har ingen aktiv nedtrapningsplan i dag.")

    daily_limit, consumed = data

    return {
        "daily_limit": daily_limit,
        "consumed": consumed,
        "remaining": max(daily_limit - consumed, 0),
        "exceeded": consumed > daily_limit
    }
