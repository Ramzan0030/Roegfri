"""Tester at en enhed kun kan oprettes med en ejer, der er en rigtig bruger."""

import pytest
from app import opret_enhed


def test_enhed_faar_ejer(monkeypatch):
    sql = []

    def fake_get_user(navn):
        return (1, "ramzan", "user")

    def fake_create(navn, rolle):
        return (10, "nyt_token")

    def fake_run(kommando, data=(), fetch=None):
        sql.append(data)

    monkeypatch.setattr(opret_enhed, "get_user_by_username", fake_get_user)
    monkeypatch.setattr(opret_enhed, "create_user_with_token", fake_create)
    monkeypatch.setattr(opret_enhed, "run", fake_run)

    token = opret_enhed.opret_enhed("boks1", "ramzan")

    assert token == "nyt_token"
    assert sql == [(1, 10)]


def test_ejer_findes_ikke(monkeypatch):
    def fake_get_user(navn):
        return None

    monkeypatch.setattr(opret_enhed, "get_user_by_username", fake_get_user)

    with pytest.raises(ValueError):
        opret_enhed.opret_enhed("boks1", "ukendt")


def test_kontaktperson_kan_ikke_eje_en_boks(monkeypatch):
    def fake_get_user(navn):
        return (2, "abdi", "contact")

    monkeypatch.setattr(opret_enhed, "get_user_by_username", fake_get_user)

    with pytest.raises(ValueError):
        opret_enhed.opret_enhed("boks1", "abdi")
