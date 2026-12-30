import json
import runpy
import sys
from pathlib import Path

import web_double

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "apps")]

from backend.src.features.sync.gateways import FOLDER, load_engine
from backend.src.features.sync.gateways.client import Caller

SAMPLES = Path(__file__).parent / "fixtures"
problems = runpy.run_path(str(ROOT / "config/scripts/source_check.py"))["problems"]
JSON = {"Content-Type": "application/json"}


class Website:
    def __init__(self, answer):
        self.calls = []
        self.answer = answer

    def __call__(self, request):
        self.calls.append(request)
        return self.answer(request)


def engine(name):
    return load_engine(FOLDER / name)


def ask(name, subject, answer, deadline=None):
    website = Website(answer)
    return engine(name).look_up(subject, Caller(web_double.MockTransport(website)), deadline), website


def reply(body, status=200, headers=JSON):
    return web_double.Response(status, content=json.dumps(body).encode(), headers=headers)
