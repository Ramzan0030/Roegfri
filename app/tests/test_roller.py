"""Tester rolleadgangen: 401 uden gyldigt token, 403 med forkert rolle."""

from app.api import app

client = app.test_client()
TOKEN = {"Authorization": "Bearer " + "A" * 32}


def log_ind_som(monkeypatch, rolle):
    # Vi snyder databasen: alle tokens giver en bruger med denne rolle
    def fake_get_user_by_token(token):
        return (1, "test", rolle)

    monkeypatch.setattr("app.api.get_user_by_token", fake_get_user_by_token)


# 401: intet eller ukendt token

def test_mangler_token():
    response = client.get("/api/me")
    assert response.status_code == 401


def test_ukendt_token(monkeypatch):
    def fake_get_user_by_token(token):
        return None

    monkeypatch.setattr("app.api.get_user_by_token", fake_get_user_by_token)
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


# Enheden (ESP32 nr. 2) melder snyd og livstegn

def test_enhed_melder_snyd_paa_sin_ejer(monkeypatch):
    log_ind_som(monkeypatch, "device")
    gemt = []

    def fake_get_owner(device_id):
        return 5

    def fake_create_event(user_id, typ):
        gemt.append((user_id, typ))

    def fake_marker_set(enhed, board):
        pass

    monkeypatch.setattr("app.api.get_owner", fake_get_owner)
    monkeypatch.setattr("app.api.create_event", fake_create_event)
    monkeypatch.setattr("app.api.marker_set", fake_marker_set)

    # Enheden prøver at snyde med et andet user_id, men serveren bruger ejeren
    response = client.post("/api/door-opened", headers=TOKEN, json={"user_id": 99})

    assert response.status_code == 201
    assert gemt == [(5, "door_opened")]


def test_enhed_uden_ejer(monkeypatch):
    log_ind_som(monkeypatch, "device")

    def fake_get_owner(device_id):
        return None

    monkeypatch.setattr("app.api.get_owner", fake_get_owner)
    response = client.post("/api/door-opened", headers=TOKEN)
    assert response.status_code == 400


def test_enhed_sender_livstegn(monkeypatch):
    log_ind_som(monkeypatch, "device")
    set = []

    def fake_marker_set(enhed, board):
        set.append(enhed)

    monkeypatch.setattr("app.api.marker_set", fake_marker_set)
    response = client.post("/api/heartbeat", headers=TOKEN)

    assert response.status_code == 200
    assert set == ["esp32_2"]


def test_bruger_maa_ikke_sende_livstegn(monkeypatch):
    log_ind_som(monkeypatch, "user")
    response = client.post("/api/heartbeat", headers=TOKEN)
    assert response.status_code == 403


# Samtykke (GDPR artikel 9): kontaktperson uden samtykke afvises

def test_kontakt_uden_samtykke(monkeypatch):
    def fake_has_consent(user_id, kontakt):
        return False

    monkeypatch.setattr("app.api.has_consent", fake_has_consent)

    with client.session_transaction() as session:
        session["user_id"] = 2
        session["username"] = "ole"
        session["role"] = "contact"

    response = client.get("/kontakt/1")
    assert response.status_code == 403
