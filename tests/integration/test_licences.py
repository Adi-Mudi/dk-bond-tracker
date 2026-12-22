"""The licence check refuses what is not on our list (docs/stack/licences.json)."""

import importlib.util
import json
from pathlib import Path

import pytest

FILE = Path(__file__).resolve().parents[2] / "config/scripts/check_licences.py"
SPEC = importlib.util.spec_from_file_location("check_licences", FILE)
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)

MIT = "Permission is hereby granted, free of charge, to any person"
BSD3 = "Redistribution and use in source and binary forms\nNeither the name of the owner may be used"
ALLOWED = {"MIT", "BSD-3-Clause"}


def package_list(tmp_path: Path, text: str | None, **more: str) -> Path:
    folder = tmp_path / "pub/thing-1.0.0"
    folder.mkdir(parents=True)
    if text is not None:
        (folder / "LICENSE").write_text(text, encoding="utf-8")
    for file, words in more.items():
        (folder / file).write_text(words, encoding="utf-8")
    config = tmp_path / "app/.dart_tool/package_config.json"
    config.parent.mkdir(parents=True)
    config.write_text(json.dumps({"packages": [{"name": "thing", "rootUri": folder.as_uri()}]}), encoding="utf-8")
    return config


@pytest.mark.parametrize("text", [MIT, BSD3])
def test_allowed_licence_passes(tmp_path, text):
    assert check.problems(package_list(tmp_path, text), ALLOWED) == (1, [])


@pytest.mark.parametrize(
    ("text", "answer"),
    [
        ("GNU GENERAL PUBLIC LICENSE Version 3", "GPL family is not allowed"),
        (MIT + "\nGNU AFFERO GENERAL PUBLIC LICENSE", "GPL family is not allowed"),
        (MIT + "\nServer Side Public License", "SSPL is not allowed"),
        (BSD3 + "\nEuropean Union Public Licence", "EUPL is not allowed"),
        (MIT + "\nCommons Clause", "source-available is not allowed"),
        (MIT + "\nfor non-commercial use", "limited use is not allowed"),
        ("Apache License\n  Version 2.0", "Apache-2.0 is not allowed"),
        ("All rights reserved.", "no known licence"),
        (None, "no known licence"),
    ],
)
def test_other_licence_is_refused(tmp_path, text, answer):
    assert check.problems(package_list(tmp_path, text), ALLOWED) == (1, [f"thing: {answer}"])


@pytest.mark.parametrize(
    ("text", "name"),
    [
        (
            "Permission to use, copy, modify, and/or distribute this software for any\npurpose with or without fee",
            "ISC",
        ),
        ("2. Altered source versions must be plainly marked as such", "Zlib"),
        ("PYTHON SOFTWARE FOUNDATION LICENSE VERSION 2", "PSF-2.0"),
        ("Zope Public License (ZPL) Version 2.1", "ZPL-2.1"),
        ("UNICODE LICENSE V3", "Unicode-3.0"),
        ("SIL OPEN FONT LICENSE Version 1.1", "OFL-1.1"),
        ("May you do good and not evil.", "blessing (public domain)"),
        ("Apache License, Version 2.0", "Apache-2.0"),
    ],
)
def test_every_allowed_licence_is_known(text, name):
    assert check.licences(text) == {name}


def test_second_licence_file_is_read(tmp_path):
    config = package_list(tmp_path, MIT, **{"LICENSE-GPL": "GNU GENERAL PUBLIC LICENSE Version 3"})
    assert check.problems(config, ALLOWED) == (1, ["thing: GPL family is not allowed"])


@pytest.mark.parametrize("file", ["GPL.txt", "THIRD_PARTY_LICENSES", "NOTICE", "COPYRIGHT.md"])
def test_licence_file_with_another_name_is_read(tmp_path, file):
    config = package_list(tmp_path, MIT, **{file: "GNU GENERAL PUBLIC LICENSE Version 3"})
    assert check.problems(config, ALLOWED) == (1, ["thing: GPL family is not allowed"])
