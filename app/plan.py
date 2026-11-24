
from app.db import get_daily_plan_data


def validate_daily_limit(daily_limit):
    """Kontrollerer, at den daglige grænse er et heltal på mindst 0."""
    if not isinstance(daily_limit, int) or daily_limit < 0:
        raise ValueError("Den daglige grænse skal være et positivt heltal eller 0.")

    return True


def get_remaining_cigarettes(daily_limit, consumed):
    """Beregner hvor mange cigaretter der er tilbage."""
    validate_daily_limit(daily_limit)

    if consumed < 0:
        raise ValueError("Forbruget kan ikke være negativt.")

    return max(daily_limit - consumed, 0)


def is_limit_exceeded(daily_limit, consumed):
    """Kontrollerer om brugeren har overskredet sin grænse."""
    validate_daily_limit(daily_limit)

    if consumed < 0:
        raise ValueError("Forbruget kan ikke være negativt.")

    return consumed > daily_limit


def get_daily_status(daily_limit, consumed):
    """Samler dagens status i en dictionary."""
    remaining = get_remaining_cigarettes(daily_limit, consumed)
    exceeded = is_limit_exceeded(daily_limit, consumed)

    return {
        "daily_limit": daily_limit,
        "consumed": consumed,
        "remaining": remaining,
        "exceeded": exceeded
    }


def get_user_daily_status(user_id):
    """Henter dagens plan og forbrug fra databasen."""
    daily_data = get_daily_plan_data(user_id)

    if daily_data is None:
        raise ValueError("Brugeren har ingen aktiv nedtrapningsplan i dag.")

    daily_limit, consumed = daily_data

    return get_daily_status(daily_limit, consumed)
