
from app.api import app

TOKEN = "A" * 32


def test_api_me_success(monkeypatch):
    monkeypatch.setattr(
        "app.api.get_user_by_token",
        lambda token: (1, "testuser", "user")
    )

    client = app.test_client()

    response = client.get(
        "/api/me",
        headers={"Authorization": "Bearer " + TOKEN}
    )

    assert response.status_code == 200
    assert response.json["id"] == 1
    assert response.json["username"] == "testuser"
    assert response.json["role"] == "user"


def test_my_dashboard_wrong_role(monkeypatch):
    monkeypatch.setattr(
        "app.api.get_user_by_token",
        lambda token: (1, "testcontact", "contact")
    )

    client = app.test_client()

    response = client.get(
        "/api/my-dashboard",
        headers={"Authorization": "Bearer " + TOKEN}
    )

    assert response.status_code == 403


def test_door_opened_wrong_role(monkeypatch):
    monkeypatch.setattr(
        "app.api.get_user_by_token",
        lambda token: (1, "testuser", "user")
    )

    client = app.test_client()

    response = client.post(
        "/api/door-opened",
        headers={"Authorization": "Bearer " + TOKEN},
        json={"user_id": 5}
    )

    assert response.status_code == 403


def test_door_opened_missing_user_id(monkeypatch):
    monkeypatch.setattr(
        "app.api.get_user_by_token",
        lambda token: (1, "device", "device")
    )

    client = app.test_client()

    response = client.post(
        "/api/door-opened",
        headers={"Authorization": "Bearer " + TOKEN},
        json={}
    )

    assert response.status_code == 400


def test_door_opened_invalid_user_id(monkeypatch):
    monkeypatch.setattr(
        "app.api.get_user_by_token",
        lambda token: (1, "device", "device")
    )

    client = app.test_client()

    response = client.post(
        "/api/door-opened",
        headers={"Authorization": "Bearer " + TOKEN},
        json={"user_id": "abc"}
    )

    assert response.status_code == 400


def test_door_opened_success(monkeypatch):
    calls = []

    monkeypatch.setattr(
        "app.api.get_user_by_token",
        lambda token: (1, "device", "device")
    )

    monkeypatch.setattr(
        "app.api.create_event",
        lambda user_id, event_type: calls.append(
            (user_id, event_type)
        )
    )

    client = app.test_client()

    response = client.post(
        "/api/door-opened",
        headers={"Authorization": "Bearer " + TOKEN},
        json={"user_id": 5}
    )

    assert response.status_code == 201
    assert calls == [(5, "door_opened")]
