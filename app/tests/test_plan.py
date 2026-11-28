"""Tester planlogikken: grænse, forbrug og hvor mange der er tilbage."""

import pytest
from app import plan


def saet_dagens_data(monkeypatch, graense, forbrug):
    # Vi snyder databasen: (daglig grænse, forbrug i dag)
    def fake_get_daily_plan_data(user_id):
        return (graense, forbrug)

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