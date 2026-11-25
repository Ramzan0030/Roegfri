"""Opretter databasens tabeller. Køres én gang: python3 -m app.init_db"""
from app.db import run


def create_tables():
    run("""
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username VARCHAR(50) UNIQUE NOT NULL,
            role VARCHAR(20) NOT NULL,
            token_hash VARCHAR(64) UNIQUE
        );

        CREATE TABLE IF NOT EXISTS plans (
            id SERIAL PRIMARY KEY,
            user_id INTEGER REFERENCES users(id),
            daily_limit INTEGER NOT NULL,
            start_date DATE NOT NULL,
            quit_date DATE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS events (
            id SERIAL PRIMARY KEY,
            user_id INTEGER REFERENCES users(id),
            event_type VARCHAR(50) NOT NULL,
            event_time TIMESTAMP NOT NULL
        );

        CREATE TABLE IF NOT EXISTS consent (
            id SERIAL PRIMARY KEY,
            user_id INTEGER REFERENCES users(id),
            contact_username VARCHAR(50) NOT NULL,
            consent_given BOOLEAN NOT NULL DEFAULT FALSE
        );

        ALTER TABLE users ADD COLUMN IF NOT EXISTS token_hash VARCHAR(64) UNIQUE;
    """)
    print("Databasens tabeller er oprettet.")


if __name__ == "__main__":
    create_tables()
