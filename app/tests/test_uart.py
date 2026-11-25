
from app import uart


def test_ping_success(monkeypatch):
    monkeypatch.setattr(uart, "send_kommando", lambda kommando: "PONG")
    assert uart.ping() == True


def test_ping_failure(monkeypatch):
    monkeypatch.setattr(uart, "send_kommando", lambda kommando: "")
    assert uart.ping() == False


def test_udlever_success(monkeypatch):
    monkeypatch.setattr(uart, "send_kommando", lambda kommando: "OK")
    assert uart.udlever() == True


def test_udlever_failure(monkeypatch):
    monkeypatch.setattr(uart, "send_kommando", lambda kommando: "")
    assert uart.udlever() == False
