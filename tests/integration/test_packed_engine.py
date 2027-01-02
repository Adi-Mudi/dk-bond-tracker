"""The engine as it goes into the app: packed, compiled and started from a folder that holds nothing else."""

import io
import json
import os
import re
import shutil
import socket
import ssl
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "config/scripts"
sys.path.insert(0, str(SCRIPTS))

import compile_engine
import pack_engine

LOAD = """
import sys
sys.path.insert(0, sys.argv[1])
from backend.src.features.sync.gateways import FOLDER, load_engines
from backend.src.features.sync.gateways.nse import day_files
from backend.src.shared.http.contract import operations
found = load_engines()
assert operations() and day_files.load()
print(len(list(FOLDER.glob("*/source.json"))), found.broken)
"""

OPEN = """
import sys
sys.path.insert(0, sys.argv[1])
from backend.src.shared import packed
packed.read_json(packed.SOURCE / "shared/config/new.json")
"""


def packed(folder, journeys=False):
    pack_engine.pack(folder, journeys)
    (folder / "build_info.json").write_text("{}", encoding="utf-8")
    compile_engine.compile_engine(folder)
    return folder


def app_of(folder, path):
    inside = io.BytesIO()
    with zipfile.ZipFile(inside, "w") as files:
        for file in folder.rglob("*"):
            if file.is_file():
                files.write(file, file.relative_to(folder).as_posix())
    with zipfile.ZipFile(path, "w") as files:
        files.writestr("assets/app.zip", inside.getvalue())
    return path


def free_port():
    with socket.socket() as one:
        one.bind(("127.0.0.1", 0))
        return one.getsockname()[1]


def health(folder, data):
    """The answer of the engine that runs from this folder alone, or what it said when it ended."""
    (data / "run").mkdir(parents=True)
    made = subprocess.run(["bash", str(SCRIPTS / "make_identity.sh")], capture_output=True, check=True, text=True).stdout
    (data / "run/identity").write_text(made, encoding="ascii")
    trust = ssl.create_default_context(cadata=re.search("-----BEGIN CERT.+?-----END CERTIFICATE-----", made, re.DOTALL)[0])
    port = free_port()
    env = {"PATH": os.environ["PATH"], "DKBT_DATA_DIR": str(data), "DKBT_PORT": str(port)}
    with subprocess.Popen(
        [sys.executable, "-B", "main.py"], cwd=folder, env=env, stderr=subprocess.PIPE, text=True
    ) as engine:
        try:
            until = time.monotonic() + 30
            while time.monotonic() < until and engine.poll() is None:
                try:
                    nonce = (data / "run/nonce").read_text(encoding="ascii")
                    asked = urllib.request.Request(f"https://127.0.0.1:{port}/health", headers={"X-DKBT-Nonce": nonce})
                    with urllib.request.urlopen(asked, timeout=5, context=trust) as answer:
                        return json.load(answer)["status"]
                except OSError:
                    time.sleep(0.1)
        finally:
            engine.kill()
        return engine.stderr.read()


@pytest.mark.parametrize("journeys", [False, True])
def test_the_packed_engine_starts(tmp_path, journeys):
    assert health(packed(tmp_path / "engine", journeys), tmp_path / "data") == "ok"


def test_the_engine_of_an_older_app_is_packed_and_starts(tmp_path):
    """The update test on the emulator builds an app from before the one list and before the door of the tests."""
    older = tmp_path / "older"
    for name in ("apps/backend", "db/on-device", "tools/db-changelog", "config/scripts"):
        shutil.copytree(ROOT / name, older / name, ignore=shutil.ignore_patterns("__pycache__", ".venv"))
    double = (older / "apps/backend/tests/web_double.py").rename(tmp_path / "httpx.py")
    (tmp_path / "app.apk").touch()
    asked = ["bash", str(SCRIPTS / "update_test.sh"), str(older), str(tmp_path / "app.apk"), "pack"]
    subprocess.run(asked, check=True, timeout=30)
    engine = older / "apps/frontend/build/engine-older"
    shutil.copy(double, engine)  # an older app brings its own web part, HTTPX; today's engine has it no more
    assert health(engine, tmp_path / "data") == "ok"


def test_the_packed_engine_loads_every_website(tmp_path):
    folder = packed(tmp_path / "engine")
    done = subprocess.run(
        [sys.executable, "-B", "-c", LOAD, str(folder)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    websites = len(list((ROOT / "apps/backend/src/features/sync/gateways").glob("*/source.json")))
    assert (done.returncode, done.stdout.strip()) == (0, f"{websites} {{}}"), done.stderr


def test_a_finished_app_with_all_files_passes(tmp_path):
    for journeys in (False, True):
        folder = packed(tmp_path / f"engine-{journeys}", journeys)
        assert pack_engine.problems(app_of(folder, tmp_path / "app.apk"), journeys) == []


@pytest.mark.parametrize(
    "name", [name.removeprefix(f"{ROOT}/apps/backend/src/") for name in map(str, pack_engine.listed(ROOT))]
)
def test_a_file_that_is_missing_in_the_app_is_named(tmp_path, name):
    folder = packed(tmp_path / "engine")
    (folder / "backend/src" / name).unlink()
    assert pack_engine.problems(app_of(folder, tmp_path / "app.apk")) == [f"backend/src/{name} is missing in the app"]


def test_the_check_ends_the_build(tmp_path):
    folder = packed(tmp_path / "engine")
    good = app_of(folder, tmp_path / "good.apk")
    (folder / "backend/src/shared/config/engine-settings.json").unlink()
    (folder / "extra.txt").write_text("x", encoding="utf-8")
    bad = app_of(folder, tmp_path / "bad.apk")
    assert pack_engine.main(["check", str(good)]) == 0
    assert pack_engine.main(["check", str(good), str(bad)]) == 1
    assert len(pack_engine.problems(bad)) == 2


def test_a_listed_file_that_does_not_exist_stops_the_packing(tmp_path):
    shutil.copytree(
        ROOT / "apps/backend/src", tmp_path / "apps/backend/src", ignore=shutil.ignore_patterns("__pycache__")
    )
    (tmp_path / "apps/backend/src/shared/http/operations.json").unlink()
    with pytest.raises(SystemExit, match="operations.json"):
        pack_engine.listed(tmp_path)


def test_the_engine_refuses_a_file_that_is_not_in_the_list(tmp_path):
    folder = tmp_path / "engine"
    pack_engine.pack(folder)
    (folder / "backend/src/shared/config/new.json").write_text("{}", encoding="utf-8")
    done = subprocess.run(
        [sys.executable, "-B", "-c", OPEN, str(folder)], capture_output=True, text=True, timeout=30, check=False
    )
    assert done.returncode == 1 and "NotPacked: new.json" in done.stderr


def test_only_the_one_door_looks_for_files_beside_the_code():
    source = ROOT / "apps/backend/src"
    asks = re.compile(r"\b__file__\b|\bimportlib\.resources\b|\bpkgutil\b|\b__path__\b")
    found = {
        file.relative_to(source).as_posix()
        for file in source.rglob("*.py")
        if asks.search(file.read_text(encoding="utf-8"))
    }
    assert found == {"shared/packed.py", "main.py"}


def test_the_build_packs_and_looks_with_this_list():
    build = (SCRIPTS / "build_android.sh").read_text(encoding="utf-8")
    assert 'pack_engine.py" pack "$ENGINE"' in build and "rsync" not in build
    assert (
        'engine_inside journeys "$APKS/app-$KIND.apk"' in build
        and 'engine_inside "${WAY[@]}" build/app/outputs/flutter-apk/app-*-"$WORD".apk' in build
    )
