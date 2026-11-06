"""Webserver for Røgfri boksen."""
from apiflask import APIFlask
from flask import render_template
import plotly.graph_objects as go
 
app = APIFlask(__name__, title="Røgfri API", version="1.0")
 
 
@app.get("/")
@app.doc(hide=True)
def forside():
    # Testdata, indtil databasen er klar
    dage = ["Man", "Tir", "Ons", "Tor", "Fre", "Lør", "Søn"]
    plan = [10, 9, 8, 7, 6, 5, 4]
    faktisk = [10, 9, 9, 7, 6, 6, 4]
    tilbage = 3
 
    # Graf: faktisk forbrug som søjler og planen som linje
    graf = go.Figure()
    graf.add_bar(x=dage, y=faktisk, name="Faktisk forbrug")
    graf.add_scatter(x=dage, y=plan, name="Plan")
    graf_html = graf.to_html(full_html=False)
 
    return render_template(
        "index.html",
        graf=graf_html,
        tilbage=tilbage,
        kvote=plan[-1],
        brugt=faktisk[-1],
    )
 