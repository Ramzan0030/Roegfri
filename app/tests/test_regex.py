"""Tester regex for UART beskeder og tokens."""

from app.regex import valid_uart_message, valid_token


def test_gyldige_uart_beskeder():
    assert valid_uart_message("PONG")
    assert valid_uart_message("OK")
    assert valid_uart_message("FEJL")


def test_ugyldige_uart_beskeder():
    assert not valid_uart_message("HELLO")
    assert not valid_uart_message("FEJL:5")
    assert not valid_uart_message("")


def test_gyldigt_token():
    assert valid_token("A" * 32)
    assert valid_token("abc_DEF-123" * 3)


def test_for_kort_token():
    # Quantifier {32,}: 31 tegn er én for lidt
    assert not valid_token("A" * 31)


def test_token_med_forbudte_tegn():
    # Klassen [A-Za-z0-9_-] tillader ikke mellemrum eller specialtegn
    assert not valid_token("A" * 31 + "!")
    assert not valid_token("A" * 31 + " ")
