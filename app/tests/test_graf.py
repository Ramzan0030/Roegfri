from app.api import chart_bars


def test_hoejeste_soejle_naar_toppen():
    days = [
        {"date": "01/12", "consumption": 10, "daily_limit": 8},
        {"date": "02/12", "consumption": 5, "daily_limit": 8},
    ]
    chart = chart_bars(days)

    # Toppen af grafen er y=40 og bunden y=340
    assert chart["bars"][0]["y"] == 40
    assert chart["bars"][1]["y"] == 190
    assert chart["ticks"][0]["value"] == 0


def test_over_graensen_markeres():
    days = [
        {"date": "01/12", "consumption": 9, "daily_limit": 8},
        {"date": "02/12", "consumption": 8, "daily_limit": 8},
    ]
    chart = chart_bars(days)

    assert chart["bars"][0]["over"] is True
    assert chart["bars"][1]["over"] is False


def test_dag_uden_plan_har_ingen_graensepunkt():
    days = [
        {"date": "01/12", "consumption": 3, "daily_limit": None},
        {"date": "02/12", "consumption": 3, "daily_limit": 5},
    ]
    chart = chart_bars(days)

    assert len(chart["limit_points"]) == 1
    assert chart["bars"][0]["over"] is False


def test_ingen_data_giver_ingen_graf():
    assert chart_bars([]) is None
