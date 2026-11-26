"""Tester rolleadgangen: 401 uden gyldigt token, 403 med forkert rolle."""

from app.api import app

client = app.test_client()
TOKEN = {"Authorization": "Bearer " + "A" * 32}


def log_ind_som(monkeypatch, rolle):
    # Vi snyder databasen: alle tokens giver en bruger med denne rolle
    monkeypatch.setattr("app.api.get_user_by_token", lambda token: (1, "test", rolle))


# 401: intet eller ukendt token

def test_mangler_token():
    response = client.get("/api/me")
    assert response.status_code == 401


def test_ukendt_token(monkeypatch):
    monkeypatch.setattr("app.api.get_user_by_token", lambda token: None)
    response = client.get("/api/me", headers=TOKEN)
    assert response.status_code == 401


# 200 og 403: rigtig og forkert rolle

def test_bruger_ser_egne_data(monkeypatch):
    log_ind_som(monkeypatch, "user")
    response = client.get("/api/me", headers=TOKEN)
    assert response.status_code == 200
    assert response.json["role"] == "user"


def test_kontakt_maa_ikke_se_bruger_dashboard(monkeypatch):
    log_ind_som(monkeypatch, "contact")
    response = client.get("/api/my-dashboard", headers=TOKEN)
    assert response.status_code == 403


def test_bruger_maa_ikke_melde_snyd(monkeypatch):
    log_ind_som(monkeypatch, "user")
    response = client.post("/api/door-opened", headers=TOKEN, json={"user_id": 5})
    assert response.status_code == 403


# Enheden (ESP32 nr. 2) melder snyd

def test_enhed_melder_snyd(monkeypatch):
    log_ind_som(monkeypatch, "device")
    gemt = []
    monkeypatch.setattr("app.api.create_event", lambda user_id, typ: gemt.append((user_id, typ)))

    response = client.post("/api/door-opened", headers=TOKEN, json={"user_id": 5})

    assert response.status_code == 201
    assert gemt == [(5, "door_opened")]


def test_enhed_uden_user_id(monkeypatch):
    log_ind_som(monkeypatch, "device")
    response = client.post("/api/door-opened", headers=TOKEN, json={})
    assert response.status_code == 400


# Samtykke (GDPR artikel 9): kontaktperson uden samtykke afvises

def test_kontakt_uden_samtykke(monkeypatch):
    monkeypatch.setattr("app.api.has_consent", lambda user_id, kontakt: False)

    with client.session_transaction() as session:
        session["user_id"] = 2
        session["username"] = "ole"
        session["role"] = "contact"

    response = client.get("/kontakt/1")
    assert response.status_code == 403
