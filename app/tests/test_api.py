
import pytest
from werkzeug.exceptions import Unauthorized, Forbidden

from app.api import app, check_token


def test_unknown_token(monkeypatch):
    monkeypatch.setattr(
        "app.api.get_user_by_token",
        lambda token: None
    )

    with app.test_request_context(
        headers={"Authorization": "Bearer " + "A" * 32}
    ):
        with pytest.raises(Unauthorized):
            check_token("user")


def test_missing_token(monkeypatch):
    monkeypatch.setattr(
        "app.api.get_user_by_token",
        lambda token: None
    )

    with app.test_request_context():
        with pytest.raises(Unauthorized):
            check_token("user")


def test_wrong_role(monkeypatch):
    monkeypatch.setattr(
        "app.api.get_user_by_token",
        lambda token: (1, "test", "contact")
    )

    with app.test_request_context(
        headers={"Authorization": "Bearer " + "A" * 32}
    ):
        with pytest.raises(Forbidden):
            check_token("user")


def test_correct_role(monkeypatch):
    user = (1, "test", "user")

    monkeypatch.setattr(
        "app.api.get_user_by_token",
        lambda token: user
    )

    with app.test_request_context(
        headers={"Authorization": "Bearer " + "A" * 32}
    ):
        assert check_token("user") == user
