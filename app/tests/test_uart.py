"""Tester UART funktionerne uden en rigtig ESP32."""

from app import uart


def test_ping_svarer(monkeypatch):
    monkeypatch.setattr(uart, "send_kommando", lambda kommando: "PONG")
    assert uart.ping() is True


def test_ping_intet_svar(monkeypatch):
    monkeypatch.setattr(uart, "send_kommando", lambda kommando: "")
    assert uart.ping() is False


def test_udlever_ok(monkeypatch):
    monkeypatch.setattr(uart, "send_kommando", lambda kommando: "OK")
    assert uart.udlever() is True


def test_udlever_fejl(monkeypatch):
    monkeypatch.setattr(uart, "send_kommando", lambda kommando: "FEJL")
    assert uart.udlever() is False
