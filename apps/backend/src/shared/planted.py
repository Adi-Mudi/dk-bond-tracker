"""Planted on purpose: user input chooses the file that is opened."""

from pathlib import Path

from flask import Flask, request

app = Flask(__name__)


@app.route("/planted")
def planted() -> str:
    return Path(request.args["file"]).read_text(encoding="utf-8")
