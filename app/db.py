
import os
import hashlib
import secrets

import psycopg2


def get_connection():
    return psycopg2.connect(
        host="localhost",
        database="roegfri_db",
        user="postgres",
        password=os.getenv("DB_PASSWORD"),
        port="5432"
    )


def create_user(username, role):
    allowed_roles = ["user", "contact", "device"]

    if role not in allowed_roles:
        raise ValueError("Ugyldig brugerrolle.")

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO users (username, role)
            VALUES (%s, %s)
            RETURNING id;
            """,
            (username, role)
        )
        user_id = cursor.fetchone()[0]
        connection.commit()
        return user_id

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def create_user_with_token(username, role):
    allowed_roles = ["user", "contact", "device"]

    if role not in allowed_roles:
        raise ValueError("Ugyldig brugerrolle.")

    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO users (username, role, token_hash)
            VALUES (%s, %s, %s)
            ON CONFLICT (username)
            DO UPDATE SET
                role = EXCLUDED.role,
                token_hash = EXCLUDED.token_hash
            RETURNING id;
            """,
            (username, role, token_hash)
        )

        user_id = cursor.fetchone()[0]
        connection.commit()
        return user_id, token

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def get_user_by_token(token):
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            SELECT id, username, role
            FROM users
            WHERE token_hash = %s;
            """,
            (token_hash,)
        )
        return cursor.fetchone()

    finally:
        cursor.close()
        connection.close()


def get_user_by_username(username):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            SELECT id, username, role
            FROM users
            WHERE username = %s;
            """,
            (username,)
        )
        return cursor.fetchone()

    finally:
        cursor.close()
        connection.close()


def get_users():
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("SELECT * FROM users ORDER BY id;")
        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


def create_plan(user_id, daily_limit, start_date, quit_date):
    if daily_limit < 0:
        raise ValueError("Det daglige antal må ikke være negativt.")

    if quit_date <= start_date:
        raise ValueError("Stopdatoen skal være efter startdatoen.")

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO plans
            (user_id, daily_limit, start_date, quit_date)
            VALUES (%s, %s, %s, %s)
            RETURNING id;
            """,
            (user_id, daily_limit, start_date, quit_date)
        )

        plan_id = cursor.fetchone()[0]
        connection.commit()
        return plan_id

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def get_plans(user_id):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            SELECT id, user_id, daily_limit, start_date, quit_date
            FROM plans
            WHERE user_id = %s
            ORDER BY start_date;
            """,
            (user_id,)
        )
        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


def create_event(user_id, event_type):
    allowed_events = ["cigarette_dispensed", "door_opened"]

    if event_type not in allowed_events:
        raise ValueError("Ugyldig hændelsestype.")

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO events (user_id, event_type, event_time)
            VALUES (%s, %s, CURRENT_TIMESTAMP)
            RETURNING id;
            """,
            (user_id, event_type)
        )

        event_id = cursor.fetchone()[0]
        connection.commit()
        return event_id

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def get_events(user_id):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            SELECT id, user_id, event_type, event_time
            FROM events
            WHERE user_id = %s
            ORDER BY event_time;
            """,
            (user_id,)
        )
        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


def give_consent(user_id, contact_username):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            UPDATE consent
            SET consent_given = TRUE
            WHERE user_id = %s
            AND contact_username = %s;
            """,
            (user_id, contact_username)
        )

        if cursor.rowcount == 0:
            cursor.execute(
                """
                INSERT INTO consent
                (user_id, contact_username, consent_given)
                VALUES (%s, %s, TRUE);
                """,
                (user_id, contact_username)
            )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def revoke_consent(user_id, contact_username):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            UPDATE consent
            SET consent_given = FALSE
            WHERE user_id = %s
            AND contact_username = %s;
            """,
            (user_id, contact_username)
        )
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def has_consent(user_id, contact_username):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            SELECT EXISTS (
                SELECT 1
                FROM consent
                WHERE user_id = %s
                AND contact_username = %s
                AND consent_given = TRUE
            );
            """,
            (user_id, contact_username)
        )
        return cursor.fetchone()[0]

    finally:
        cursor.close()
        connection.close()


def get_consented_users(contact_username):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            SELECT u.id, u.username
            FROM users u
            JOIN consent c ON c.user_id = u.id
            WHERE c.contact_username = %s
            AND c.consent_given = TRUE
            AND u.role = 'user'
            ORDER BY u.username;
            """,
            (contact_username,)
        )
        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


def get_daily_plan_data(user_id):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            SELECT
                p.daily_limit,
                (
                    SELECT COUNT(*)
                    FROM events e
                    WHERE e.user_id = p.user_id
                    AND e.event_type = 'cigarette_dispensed'
                    AND e.event_time::date = CURRENT_DATE
                ) AS consumed
            FROM plans p
            WHERE p.user_id = %s
            AND p.start_date <= CURRENT_DATE
            AND p.quit_date >= CURRENT_DATE
            ORDER BY p.start_date DESC
            LIMIT 1;
            """,
            (user_id,)
        )
        return cursor.fetchone()

    finally:
        cursor.close()
        connection.close()
