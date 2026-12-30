"""Every outside library stands behind one own file, and settings come from a file (line 11 of the audit list)."""

import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / f"config/scripts/{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


doors, settings = load("check_wrappers"), load("gen_app_settings")
PAGE, SERVICE = "apps/frontend/lib/page.dart", "apps/backend/src/service.py"


@pytest.fixture
def project(tmp_path):
    given = {
        "app": {"own": ["app", "flutter"], "doors": {"http": "apps/frontend/lib/web.dart"}},
        "engine": {"own": ["backend"], "doors": {"flask": "apps/backend/src/web.py"}},
    }
    for name, text in {
        doors.DOORS: json.dumps(given),
        "apps/frontend/lib/web.dart": "export 'package:http/http.dart' show Client;\n",
        PAGE: "import 'package:app/web.dart';\nimport 'package:flutter/material.dart';\n",
        "apps/backend/src/web.py": "from flask import Flask\n",
        SERVICE: "import json\n\nfrom backend.src.web import Flask\n",
    }.items():
        file = tmp_path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")
    return tmp_path


def test_the_project_passes():
    assert doors.main() == 0
    assert settings.main(True) == 0


def test_a_clean_project_passes(project):
    assert doors.problems(project) == []


@pytest.mark.parametrize(
    ("file", "line", "told"),
    [
        (PAGE, "import 'package:http/http.dart' as http;", "only apps/frontend/lib/web.dart imports http"),
        (PAGE, "import 'package:dio/dio.dart';", "dio has no door"),
        (SERVICE, "def f():\n    import flask", "only apps/backend/src/web.py imports flask"),
        (SERVICE, "from requests.auth import x", "requests has no door"),
    ],
)
def test_a_library_beside_its_door_is_named(project, file, line, told):
    (project / file).write_text(line + "\n", encoding="utf-8")
    assert any(one.startswith(file) and told in one for one in doors.problems(project))


def test_a_door_without_its_library_is_named(project):
    (project / "apps/frontend/lib/web.dart").write_text("\n", encoding="utf-8")
    assert doors.problems(project) == ["apps/frontend/lib/web.dart: the door of http does not import it"]


def test_no_address_and_no_version_stands_in_the_code():
    network = ROOT / "apps/frontend/lib/core/network"
    for file in network.glob("*.dart"):
        text = re.sub(r"///.*", "", file.read_text(encoding="utf-8"))
        assert not re.search(r"127\.0\.0\.1|localhost|https?://\w|\b5000\b", text), file.name
    for file in (ROOT / "apps/frontend/android").rglob("*.gradle.kts"):
        used = re.findall(r'id\("([^"]+)"\) version', file.read_text(encoding="utf-8"))
        assert set(used) <= {"dev.flutter.flutter-plugin-loader"}, file.name


def test_the_times_of_the_settings_file_reach_the_app():
    given = json.loads(settings.SETTINGS.read_text(encoding="utf-8"))
    given["wait_ms"]["read"] = 700
    given["engine"]["port"] = 5001
    text = settings.body(given)
    assert "waitRead = Duration(milliseconds: 700);" in text
    assert "enginePort = 5001;" in text
