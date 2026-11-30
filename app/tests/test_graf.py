from app.api import chart_bars


def test_hoejeste_vaerdi_bliver_100_procent():
    days = [
        {"date": "01/12", "consumption": 10, "daily_limit": 8},
        {"date": "02/12", "consumption": 5, "daily_limit": 8},
    ]
    bars = chart_bars(days)

    assert bars[0]["height"] == 100
    assert bars[1]["height"] == 50
    assert bars[0]["limit_pos"] == 80


def test_over_graensen_markeres():
    days = [
        {"date": "01/12", "consumption": 9, "daily_limit": 8},
        {"date": "02/12", "consumption": 8, "daily_limit": 8},
    ]
    bars = chart_bars(days)

    assert bars[0]["over"] is True
    assert bars[1]["over"] is False


def test_dag_uden_plan_har_ingen_graense():
    days = [{"date": "01/12", "consumption": 3, "daily_limit": None}]
    bars = chart_bars(days)

    assert bars[0]["limit_pos"] is None
    assert bars[0]["over"] is False


def test_ingen_data_giver_ingen_graf():
    assert chart_bars([]) is None
