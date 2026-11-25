from app.regex import valid_uart_message, valid_token

def test_valid_uart_message():
    assert valid_uart_message("PONG") == True
    assert valid_uart_message("OK") == True
    assert valid_uart_message("FEJL") == True

def test_invalid_uart_message():
    assert valid_uart_message("HELLO") == False
    assert valid_uart_message("FEJL:5") == False

def test_valid_token():
    assert valid_token("A" * 32) == True

def test_invalid_token():
    assert valid_token("123") == False