
import pytest
from app import plan

def test_daily_status(monkeypatch):
    monkeypatch.setattr(plan, "get_daily_plan_data", lambda user_id: (10, 4))

    result = plan.get_user_daily_status(1)

    assert result["daily_limit"] == 10
    assert result["consumed"] == 4
    assert result["remaining"] == 6
    assert result["exceeded"] == False

def test_limit_reached(monkeypatch):
    monkeypatch.setattr(plan, "get_daily_plan_data", lambda user_id: (10, 10))

    result = plan.get_user_daily_status(1)

    assert result["remaining"] == 0
    assert result["exceeded"] == False

def test_limit_exceeded(monkeypatch):
    monkeypatch.setattr(plan, "get_daily_plan_data", lambda user_id: (10, 12))

    result = plan.get_user_daily_status(1)

    assert result["remaining"] == 0
    assert result["exceeded"] == True

def test_no_active_plan(monkeypatch):
    monkeypatch.setattr(plan, "get_daily_plan_data", lambda user_id: None)

    with pytest.raises(ValueError):
        plan.get_user_daily_status(1)