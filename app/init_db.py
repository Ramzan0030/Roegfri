
from app.db import get_connection


def create_tables():
    connection = get_connection()
    cursor = connection.cursor()

    try:
        # 1. Brugere og roller
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username VARCHAR(50) UNIQUE NOT NULL,
                role VARCHAR(20) NOT NULL
            );
        """)

        # 2. Nedtrapningsplaner
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS plans (
                id SERIAL PRIMARY KEY,
                user_id INTEGER REFERENCES users(id),
                daily_limit INTEGER NOT NULL,
                start_date DATE NOT NULL,
                quit_date DATE NOT NULL
            );
        """)

        # 3. Hændelser
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id SERIAL PRIMARY KEY,
                user_id INTEGER REFERENCES users(id),
                event_type VARCHAR(50) NOT NULL,
                event_time TIMESTAMP NOT NULL
            );
        """)

        # 4. Samtykke
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS consent (
                id SERIAL PRIMARY KEY,
                user_id INTEGER REFERENCES users(id),
                contact_username VARCHAR(50) NOT NULL,
                consent_given BOOLEAN NOT NULL DEFAULT FALSE
            );
        """)

        # 5. Tilføj token_hash til eksisterende users-tabel
        cursor.execute("""
            ALTER TABLE users
            ADD COLUMN IF NOT EXISTS token_hash VARCHAR(64) UNIQUE;
        """)

        connection.commit()
        print("Databasetabellerne er opdateret!")
        print("Users-tabellen har nu også token_hash.")

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    create_tables()
