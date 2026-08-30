import requests
from flask import Flask


app = Flask(__name__)


@app.route('/')
def index():
    city = "rasht"
    try:
        res = requests.get(f"http://wttr.in/{city}?format=3", timeout=3)
        return f"weather in {city}:\n{res.text}"
    except Exception as e:
        return f"ERROR in get data: {e}"


if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5555)
