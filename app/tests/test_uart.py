"""Tester UART funktionerne uden en rigtig ESP32."""

from app import uart


def test_ping_svarer(monkeypatch):
    def fake_send_kommando(kommando):
        return "PONG"

    monkeypatch.setattr(uart, "send_kommando", fake_send_kommando)
    assert uart.ping() is True


def test_ping_intet_svar(monkeypatch):
    def fake_send_kommando(kommando):
        return ""

    monkeypatch.setattr(uart, "send_kommando", fake_send_kommando)
    assert uart.ping() is False


def test_udlever_ok(monkeypatch):
    def fake_send_kommando(kommando):
        return "OK"

    monkeypatch.setattr(uart, "send_kommando", fake_send_kommando)
    assert uart.udlever() is True


def test_udlever_fejl(monkeypatch):
    def fake_send_kommando(kommando):
        return "FEJL"

    monkeypatch.setattr(uart, "send_kommando", fake_send_kommando)
    assert uart.udlever() is False
