"""Tester planlogikken: grænse, forbrug og hvor mange der er tilbage."""

from datetime import date, timedelta

import pytest
from app import plan


def saet_dagens_data(monkeypatch, graense, forbrug):
    # Vi snyder databasen: planen starter i dag, så dagens grænse er startgrænsen
    def fake_get_daily_plan_data(user_id):
        start = date.today()
        return (graense, start, start + timedelta(days=10), forbrug)

    monkeypatch.setattr(plan, "get_daily_plan_data", fake_get_daily_plan_data)


def test_under_graensen(monkeypatch):
    saet_dagens_data(monkeypatch, 10, 4)
    status = plan.get_user_daily_status(1)

    assert status["remaining"] == 6
    assert status["exceeded"] is False


def test_paa_graensen(monkeypatch):
    saet_dagens_data(monkeypatch, 10, 10)
    status = plan.get_user_daily_status(1)

    assert status["remaining"] == 0
    assert status["exceeded"] is False


def test_over_graensen(monkeypatch):
    saet_dagens_data(monkeypatch, 10, 12)
    status = plan.get_user_daily_status(1)

    assert status["remaining"] == 0
    assert status["exceeded"] is True


def test_ingen_aktiv_plan(monkeypatch):
    def fake_get_daily_plan_data(user_id):
        return None

    monkeypatch.setattr(plan, "get_daily_plan_data", fake_get_daily_plan_data)

    with pytest.raises(ValueError):
        plan.get_user_daily_status(1)


# Nedtrapning: grænsen skal falde fra startgrænsen til 0

def test_foerste_dag_er_startgraensen():
    assert plan.dagens_graense(10, date(2026, 12, 1), date(2026, 12, 11), date(2026, 12, 1)) == 10


def test_graensen_falder_hver_dag():
    assert plan.dagens_graense(10, date(2026, 12, 1), date(2026, 12, 11), date(2026, 12, 2)) == 9
    assert plan.dagens_graense(10, date(2026, 12, 1), date(2026, 12, 11), date(2026, 12, 6)) == 5


def test_stopdagen_er_nul():
    assert plan.dagens_graense(10, date(2026, 12, 1), date(2026, 12, 11), date(2026, 12, 11)) == 0


def test_status_bruger_dagens_graense(monkeypatch):
    # Planen startede for 5 dage siden og slutter om 5 dage: 10 bliver til 5
    def fake_get_daily_plan_data(user_id):
        i_dag = date.today()
        return (10, i_dag - timedelta(days=5), i_dag + timedelta(days=5), 2)

    monkeypatch.setattr(plan, "get_daily_plan_data", fake_get_daily_plan_data)
    status = plan.get_user_daily_status(1)

    assert status["daily_limit"] == 5
    assert status["remaining"] == 3
