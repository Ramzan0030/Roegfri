
import os
import hashlib
import secrets

import psycopg2


def get_connection():
    return psycopg2.connect(
        host="localhost",
        database="roegfri_db",
        # Appen logger ind som roegfri_app, som kun må læse og skrive data (ikke ændre tabeller)
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD"),
        port="5432"
    )


def run(sql, data=(), fetch=None):
    # Fælles funktion: åbner forbindelsen, kører SQL og lukker igen
    # fetch: None = intet svar, "one" = én række, "all" = alle rækker
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(sql, data)

        result = None
        if fetch == "one":
            result = cursor.fetchone()
        elif fetch == "all":
            result = cursor.fetchall()

        connection.commit()
        return result

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


# Brugere

def create_user_with_token(username, role):
    if role not in ["user", "contact", "device"]:
        raise ValueError("Ugyldig brugerrolle.")

    token = secrets.token_urlsafe(32)

    row = run(
        """
        INSERT INTO users (username, role, token_hash)
        VALUES (%s, %s, %s)
        ON CONFLICT (username)
        DO UPDATE SET role = EXCLUDED.role, token_hash = EXCLUDED.token_hash
        RETURNING id;
        """,
        (username, role, hash_token(token)),
        fetch="one"
    )

    return row[0], token


def get_user_by_token(token):
    return run(
        "SELECT id, username, role FROM users WHERE token_hash = %s;",
        (hash_token(token),),
        fetch="one"
    )


def get_user_by_username(username):
    return run(
        "SELECT id, username, role FROM users WHERE username = %s;",
        (username,),
        fetch="one"
    )


def get_owner(device_id):
    # Den bruger, som enheden (ESP32 nr. 2) hører til
    row = run("SELECT owner_id FROM users WHERE id = %s;", (device_id,), fetch="one")
    return row[0] if row else None


# Planer

def create_plan(user_id, daily_limit, start_date, quit_date):
    row = run(
        """
        INSERT INTO plans (user_id, daily_limit, start_date, quit_date)
        VALUES (%s, %s, %s, %s)
        RETURNING id;
        """,
        (user_id, daily_limit, start_date, quit_date),
        fetch="one"
    )

    return row[0]


def get_plans(user_id):
    return run(
        """
        SELECT id, user_id, daily_limit, start_date, quit_date
        FROM plans
        WHERE user_id = %s
        ORDER BY start_date;
        """,
        (user_id,),
        fetch="all"
    )


def get_daily_plan_data(user_id):
    # Planens startgrænse og datoer, og hvor mange cigaretter der er udleveret i dag
    return run(
        """
        SELECT
            p.daily_limit,
            p.start_date,
            p.quit_date,
            (
                SELECT COUNT(*)
                FROM events e
                WHERE e.user_id = p.user_id
                AND e.event_type = 'cigarette_dispensed'
                AND e.event_time::date = CURRENT_DATE
            )
        FROM plans p
        WHERE p.user_id = %s
        AND CURRENT_DATE BETWEEN p.start_date AND p.quit_date
        ORDER BY p.start_date DESC
        LIMIT 1;
        """,
        (user_id,),
        fetch="one"
    )


# Hændelser

def create_event(user_id, event_type):
    if event_type not in ["cigarette_dispensed", "door_opened"]:
        raise ValueError("Ugyldig hændelsestype.")

    run(
        """
        INSERT INTO events (user_id, event_type, event_time)
        VALUES (%s, %s, CURRENT_TIMESTAMP);
        """,
        (user_id, event_type)
    )


def get_events(user_id):
    return run(
        """
        SELECT id, user_id, event_type, event_time
        FROM events
        WHERE user_id = %s
        ORDER BY event_time;
        """,
        (user_id,),
        fetch="all"
    )


# GROUP BY: Tæller cigaretter pr. dag

def get_daily_consumption_counts(user_id, start_day, end_day):
    return run(
        """
        SELECT event_time::date AS day, COUNT(*) AS consumption
        FROM events
        WHERE user_id = %s
        AND event_type = 'cigarette_dispensed'
        AND event_time::date BETWEEN %s AND %s
        GROUP BY event_time::date
        ORDER BY day;
        """,
        (user_id, start_day, end_day),
        fetch="all"
    )


# HAVING: Finder dage, hvor forbruget overstiger dagsgrænsen

def get_days_over_daily_limit(user_id, start_day, end_day):
    return run(
        """
        SELECT
            e.event_time::date AS day,
            COUNT(*) AS consumption
        FROM events e
        JOIN LATERAL (
            SELECT daily_limit, start_date, quit_date
            FROM plans
            WHERE user_id = e.user_id
            AND e.event_time::date BETWEEN start_date AND quit_date
            ORDER BY start_date DESC
            LIMIT 1
        ) p ON TRUE
        WHERE e.user_id = %s
        AND e.event_type = 'cigarette_dispensed'
        AND e.event_time::date BETWEEN %s AND %s
        GROUP BY e.event_time::date
        HAVING COUNT(*) > MAX(
            ROUND(
                p.daily_limit *
                (p.quit_date - e.event_time::date)::numeric /
                NULLIF(p.quit_date - p.start_date, 0)
            )
        )
        ORDER BY day;
        """,
        (user_id, start_day, end_day),
        fetch="all"
    )


# Enheder

def marker_set(enhed, board):
    # Gemmer tidspunktet, hvor enheden sidst har meldt sig
    run(
        """
        INSERT INTO enhed_status (enhed, board, sidst_set)
        VALUES (%s, %s, now())
        ON CONFLICT (enhed) DO UPDATE SET sidst_set = now();
        """,
        (enhed, board)
    )


# Samtykke

def give_consent(user_id, contact_username):
    # Fjern et evt. gammelt samtykke først, så der aldrig er to ens
    revoke_consent(user_id, contact_username)

    run(
        """
        INSERT INTO consent (user_id, contact_username, consent_given)
        VALUES (%s, %s, TRUE);
        """,
        (user_id, contact_username)
    )


def revoke_consent(user_id, contact_username):
    run(
        "DELETE FROM consent WHERE user_id = %s AND contact_username = %s;",
        (user_id, contact_username)
    )


def has_consent(user_id, contact_username):
    row = run(
        """
        SELECT 1 FROM consent
        WHERE user_id = %s AND contact_username = %s AND consent_given = TRUE;
        """,
        (user_id, contact_username),
        fetch="one"
    )

    return row is not None


def get_consented_users(contact_username):
    return run(
        """
        SELECT u.id, u.username
        FROM users u
        JOIN consent c ON c.user_id = u.id
        WHERE c.contact_username = %s
        AND c.consent_given = TRUE
        AND u.role = 'user'
        ORDER BY u.username;
        """,
        (contact_username,),
        fetch="all"
    )
