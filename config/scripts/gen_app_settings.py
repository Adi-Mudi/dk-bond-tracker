"""Writes apps/frontend/lib/core/constants/app_settings.dart from config/settings/app/app-settings.json.

--check exits 1 when it is stale.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = ROOT / "config/settings/app/app-settings.json"
OUT = ROOT / "apps/frontend/lib/core/constants/app_settings.dart"


def time(milliseconds):
    whole = milliseconds % 1000 == 0
    return f"Duration({'seconds' if whole else 'milliseconds'}: {milliseconds // 1000 if whole else milliseconds})"


def body(given):
    engine, wait = given["engine"], given["wait_ms"]
    rows = [
        f"engineHost = '{engine['host']}'",
        f"startLook = {time(engine['start_look_ms'])}",
        f"startPoll = {time(engine['start_poll_ms'])}",
        f"startLimit = {time(engine['start_limit_ms'])}",
        f"healthLimit = {time(engine['health_limit_ms'])}",
        *(f"wait{name.capitalize()} = {time(value)}" for name, value in wait.items()),
        f"emptySecretsOnAFault = {json.dumps(given['phone']['empty_the_secrets_on_a_fault'])}",
        f"askTwiceAfterAFace = {json.dumps(given['phone']['ask_twice_after_a_face'])}",
        f"startLogKept = Duration(days: {given['start_log_days']})",
        "repeats = [\n" + "".join(f"    {time(value)},\n" for value in given["repeats_ms"]) + "  ]",
        f"getTheApp =\n      '{given['links']['get_the_app']}'",
    ]
    return (
        "// Written by config/scripts/gen_app_settings.py from config/settings/app/app-settings.json: do not edit.\n\n"
        "/// Addresses and waiting times of the app.\nabstract final class AppSettings {\n"
        + "".join(f"  static const {row};\n" for row in rows)
        + "}\n"
    )


def main(check):
    text = body(json.loads(SETTINGS.read_text(encoding="utf-8")))
    if check:
        same = OUT.exists() and OUT.read_text(encoding="utf-8") == text
        print(
            "app settings: current"
            if same
            else f"{OUT.relative_to(ROOT)} is stale: run config/scripts/gen_app_settings.py"
        )
        return 0 if same else 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv[1:]))
