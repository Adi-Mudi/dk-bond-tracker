import argparse
import dataclasses
import logging
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps"))


def saving(caller_type, folder):
    class SavingCaller(caller_type):
        def get(self, config, page, values, deadline):
            answer = super().get(config, page, values, deadline)
            name = next(name for name, one in config.pages.items() if one is page)
            folder.mkdir(parents=True, exist_ok=True)
            file = folder / f"{config.code}__{values.get('isin', 'page')}__{name}.txt"
            file.write_bytes(answer.body)
            title = re.search(rb"<title[^>]*>(.*?)</title", answer.body, re.DOTALL | re.IGNORECASE)
            said = " ".join(title.group(1).decode("utf-8", "replace").split()) if title else ""
            print(f"  page {name}: status {answer.status}, {len(answer.body)} bytes, {said!r}, saved in {file}")
            return answer

    return SavingCaller


class CallTimes(logging.Handler):
    def emit(self, record):
        call = getattr(record, "fields", {})
        if record.getMessage() == "outbound_call":
            seconds = call["durationMs"] / 1000
            print(f"  call {call['pathTemplate']}: try {call['attempt']}, status {call['status']}, {seconds:.1f}s")


def problems(check, facts):
    if facts is None:
        return [f"the bond {check['isin']} was not found"]
    empty = [f"{key} is missing" for key in check["gives"] if getattr(facts, key) in (None, ())]
    other = [
        f"{key} is {getattr(facts, key)}, not {want}"
        for key, want in check["expect"].items()
        if str(getattr(facts, key)) != str(want)
    ]
    return empty + other


def main():
    from backend.src.features.sync.gateways import load_engines
    from backend.src.features.sync.gateways.client import Caller
    from backend.src.features.sync.rules import SourceFailed, Subject

    words = argparse.ArgumentParser()
    words.add_argument("source")
    words.add_argument("--isin", action="append", default=[])
    words.add_argument("--save", action="store_true")
    given = words.parse_args()
    if given.save:
        Caller = saving(Caller, ROOT / "tmp/source-check")
    log = logging.getLogger("engine")
    log.addHandler(CallTimes())
    log.setLevel(logging.INFO)
    log.propagate = False
    found = load_engines()
    names = [given.source]
    if given.source == "all":
        names = [name for name, engine in found.ready.items() if "run_by" not in engine.config.check]
        for name in sorted(set(found.ready) - set(names)):
            print(f"SKIP {name}: its website refuses AI assistants. A person runs: make source-check SOURCE={name}")
    bad = 0
    for name in names:
        if name not in found.ready:
            print(f"FAIL {name}: {found.broken.get(name, 'no such engine')}")
            bad += 1
            continue
        engine, caller = found.ready[name], Caller()
        check = engine.config.check
        subjects = [Subject(isin) for isin in given.isin] or [Subject(check["isin"], check.get("company"))]
        for subject in subjects:
            started = time.monotonic()
            try:
                facts = engine.look_up(subject, caller)
            except SourceFailed as failure:
                print(f"FAIL {name} {subject.isin}: {failure}")
                bad += 1
                continue
            seconds = time.monotonic() - started
            if facts is None:
                print(f"{'NOT FOUND' if given.isin else 'FAIL'} {name} {subject.isin} {seconds:.1f}s")
                bad += not given.isin
                continue
            values = {k: v for k, v in dataclasses.asdict(facts).items() if v not in (None, ())}
            print(f"FOUND {name} {subject.isin} {seconds:.1f}s")
            for key, value in values.items():
                print(f"  {key}: {value}")
            wrong = [] if given.isin else problems(check, facts)
            bad += len(wrong)
            for line in wrong:
                print(f"  FAIL {line}")
            if not wrong and not given.isin:
                print(f"  pass {', '.join([*check['expect'], *check['gives']])}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
