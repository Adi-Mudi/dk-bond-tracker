"""A phone with little space: one start of the real engine on a small storage of its own (FEAT-236 XC-12).

`on_small_storage` runs this file in a process that alone sees the storage: without more rights where the computer allows
it, else by sudo, as config/scripts/speed_test.sh does. Where neither works the test fails."""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import threading
from collections.abc import Iterator
from contextlib import closing, contextmanager, nullcontext, suppress
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BLOCK, MB = 4096, 1024 * 1024
WAYS = (["unshare", "--mount", "--map-root-user"], ["sudo", "-n", "unshare", "--mount"])
MOUNT = ["mount", "-t", "tmpfs", "-o", "size=160m", "tmpfs"]


def on_small_storage(folder: Path, **asked: object) -> dict:
    """What `one_start` tells. `folder` may hold `old/`, the files of the old app."""
    phone = folder / "phone"
    phone.mkdir()
    for way in WAYS:
        if shutil.which(way[0]) and subprocess.run([*way, *MOUNT, str(phone)], capture_output=True).returncode == 0:  # noqa: S603 - fixed words
            break
    else:
        raise AssertionError("this computer gives no small storage: neither unshare nor sudo -n unshare works")
    done = subprocess.run(  # noqa: S603 - this file
        [*way, sys.executable, "-B", __file__, str(folder), json.dumps(asked)],
        capture_output=True, text=True, check=False, timeout=110,
    )  # fmt: skip
    assert done.returncode == 0, done.stderr[-3000:]
    return json.loads(done.stdout.splitlines()[-1])


def free(phone: Path) -> int:
    return shutil.disk_usage(phone).free


def leave_free(phone: Path, size: int) -> None:
    """Another app takes the rest of the storage, or gives some back."""
    with (phone / "other app").open("ab") as other:
        new = other.tell() + free(phone) - size
        if new > other.tell():
            os.posix_fallocate(other.fileno(), other.tell(), new - other.tell())
        else:
            other.truncate(new)
    assert free(phone) == size


def asked_by_the_import(data: Path) -> int:
    """1 MB and 15 times the old file with its open log, in whole blocks: a tmpfs has no smaller part."""
    size = sum(file.stat().st_size for file in (data / "bonds.db", data / "bonds.db-wal") if file.exists())
    return -(-(MB + 15 * size) // BLOCK) * BLOCK


def one_start(folder: Path, asked: dict) -> dict:
    """What is different on this phone, each of it only when it is asked for:
    space: free bytes when the engine starts. full_log: the log has its full size. later: a start before went well.
    at_check: free bytes beside what the import asks for, when it asks. left_over: a bonds.new.db of 1 MB from a start
    that was cut off. looks: the app looks for space while the import works."""
    sys.path[:0] = [str(ROOT / "apps"), str(ROOT / "tools/db-changelog")]
    phone = folder / "phone"
    subprocess.run([*MOUNT, str(phone)], check=True)  # noqa: S603 - fixed words
    data = phone / "data"
    (data / "run").mkdir(parents=True)
    os.environ |= {"DKBT_DATA_DIR": str(data), "DKBT_BUILD": "release"}
    for file in folder.glob("old/*"):
        shutil.copy(file, data)
    if asked.get("later"):
        assert start(data) == 4
    if asked.get("full_log"):
        (data / "logs").mkdir(exist_ok=True)
        for name in ("engine.jsonl", "engine.jsonl.1", "engine.jsonl.2", "engine.jsonl.3"):
            (data / "logs" / name).write_bytes(b"{}\n" * 333_333)
    if "at_check" in asked:
        space_at_the_check(phone, data, asked["at_check"])
    if asked.get("left_over"):
        (data / "bonds.new.db").write_bytes(bytes(MB))
        asked["space"] = asked_by_the_import(data) - MB // 2
    if "space" in asked:
        leave_free(phone, asked["space"])
    old = [file for file in (data / "bonds.db", data / "bonds.db-wal") if file.exists()]
    before = [file.read_bytes() for file in old]
    with looking(data / "run/space") if asked.get("looks") else nullcontext():
        code = start(data)
    log = data / "logs/engine.jsonl"
    return {
        "code": code,
        "run": sorted(file.name for file in (data / "run").iterdir()),
        "free": free(phone),
        "databases": sorted(file.name for file in data.glob("*.db")),
        "unchanged": before == [file.read_bytes() for file in old if file.exists()],
        "rows": rows(data / "bonds.db"),
        "log": log.read_text(encoding="utf-8").splitlines()[-3:] if log.exists() else [],
    }


def start(data: Path) -> object:
    """The real engine from its first line to its last. It gets no certificate, so it ends also when all went well: 4."""
    from backend.src.app import main

    (data / "run/running").touch()
    (data / "run/no_identity").touch()
    try:
        return main(ROOT / "db/on-device")
    except Exception as e:  # noqa: BLE001 - told to the test
        return type(e).__name__


def space_at_the_check(phone: Path, data: Path, beside: int) -> None:
    """The log is written before the check, so the space is set at the last step before it."""
    from backend.src.features.maintenance import old_file

    remove = old_file.remove

    def last_step_before(file: Path) -> None:
        remove(file)
        old_file.remove = remove
        leave_free(phone, asked_by_the_import(data) + beside)

    old_file.remove = last_step_before


@contextmanager
def looking(file: Path) -> Iterator[None]:
    """The small look of the app, 16 KB, written and deleted again and again, from the moment when the import works."""
    from backend.src.features.maintenance import legacy_import

    ended = threading.Event()

    def look() -> None:
        while not ended.wait(0.005):
            with suppress(OSError):
                file.write_bytes(bytes(4 * BLOCK))
            file.unlink(missing_ok=True)

    looker = threading.Thread(target=look)
    legacy_import.after_step = lambda name: looker.start() if name == "new file made" else None
    try:
        yield
    finally:
        ended.set()
        looker.join()  # a fault here: the import never began, and nothing was looked at


def rows(file: Path) -> int:
    """How many Bond Positions the new file holds; 0 for a file of the old app or none."""
    if not file.exists():
        return 0
    with closing(sqlite3.connect(f"{file.as_uri()}?mode=ro", uri=True)) as conn:
        try:
            return conn.execute("SELECT count(*) FROM bond_position").fetchone()[0]
        except sqlite3.Error:
            return 0


if __name__ == "__main__":
    print(json.dumps(one_start(Path(sys.argv[1]), json.loads(sys.argv[2]))))  # noqa: T201 - read by on_small_storage
