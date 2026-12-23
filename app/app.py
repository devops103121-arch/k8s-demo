import os
import socket
import time

from flask import Flask, jsonify, render_template_string

app = Flask(__name__)

PAGE = """<!doctype html>
<title>Helm demo</title>
<body style="font-family:sans-serif;text-align:center;padding-top:80px;color:#fff;background:{{ color }}">
  <h1>{{ message }}</h1>
  <p>Environment: <b>{{ env }}</b></p>
  <p>App version: <b>{{ version }}</b></p>
  <p>Served by pod: <b>{{ pod }}</b></p>
</body>
"""


def settings():
    return {
        "message": os.getenv("APP_MESSAGE", "Hello from Flask"),
        "color": os.getenv("APP_COLOR", "#1f4e79"),
        "env": os.getenv("APP_ENV", "local"),
        "version": os.getenv("APP_VERSION", "1.0.0"),
        "pod": socket.gethostname(),
    }


@app.get("/")
def index():
    return render_template_string(PAGE, **settings())


@app.get("/info")
def info():
    return jsonify(settings())


@app.get("/healthz")
def healthz():
    return "ok"


@app.get("/load")
def load():
    """Burn CPU for a short time so the HPA has something to react to."""
    end = time.time() + 0.2
    while time.time() < end:
        pass
    return "done"
