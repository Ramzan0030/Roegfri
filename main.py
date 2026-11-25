"""Starter Røgfri systemet."""
from app.api import app

# host 0.0.0.0 = siden kan nås fra andre enheder på netværket
# debug=False = Flask starter kun én gang, så UART porten kun åbnes én gang
app.run(host="0.0.0.0", port=5000, debug=False)
