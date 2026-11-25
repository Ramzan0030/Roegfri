
from app import db


def test_give_consent(monkeypatch):
    calls = []

    monkeypatch.setattr(
        db,
        "run",
        lambda sql, data=(), fetch=None: calls.append((sql, data))
    )

    db.give_consent(1, "kontaktperson")

    # Først fjernes gammelt samtykke, derefter gives nyt
    assert len(calls) == 2
    assert "DELETE FROM consent" in calls[0][0]
    assert "INSERT INTO consent" in calls[1][0]


def test_revoke_consent(monkeypatch):
    calls = []

    monkeypatch.setattr(
        db,
        "run",
        lambda sql, data=(), fetch=None: calls.append((sql, data))
    )

    db.revoke_consent(1, "kontaktperson")

    assert len(calls) == 1
    assert "DELETE FROM consent" in calls[0][0]
    assert calls[0][1] == (1, "kontaktperson")


def test_has_consent_true(monkeypatch):
    monkeypatch.setattr(
        db,
        "run",
        lambda sql, data=(), fetch=None: (1,)
    )

    assert db.has_consent(1, "kontaktperson") is True


def test_has_consent_false(monkeypatch):
    monkeypatch.setattr(
        db,
        "run",
        lambda sql, data=(), fetch=None: None
    )

    assert db.has_consent(1, "kontaktperson") is False
