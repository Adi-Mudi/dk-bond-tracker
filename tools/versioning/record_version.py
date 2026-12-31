#!/usr/bin/env python3
"""The version of a record stands in three fields, one directly after the other (AGENTS.md, Versioning):

    "version": "1.5.0", "versionStage": "dev.1", "versionNote": "what-changed"

The number alone stands in version, as tools/workshop-kit/master-files/record.schema.json asks. versionStage stands there only
on a work branch; the release takes it away. The programs count and compare the three as one word, 1.5.0-dev.1+what-changed,
and only this file joins and splits them. An app release, its tag and OpenAPI keep the one word.
"""

import json
import re

NUMBER = re.compile(r"\d+\.\d+\.\d+")
STAGE = re.compile(r"dev\.[1-9]\d*")
NOTE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
WORD = re.compile(r"(\d+\.\d+\.\d+)(?:-(dev\.[1-9]\d*))?(?:\+([a-z0-9]+(?:-[a-z0-9]+)*))?")
FIELDS = ("version", "versionStage", "versionNote")
HERE = re.compile(
    r'"(?P<field>version|manifestVersion)"(?P<colon>\s*:\s*)"(?P<number>[^"\\]*)"'
    r'(?:(?P<gap>\s*,\s*)"versionStage"\s*:\s*"(?P<stage>[^"\\]*)")?(?:(?P<gap2>\s*,\s*)"versionNote"\s*:\s*"(?P<note>[^"\\]*)")?'
)
# These keep the one word until main tab 5 opens their locks: the locked screens and the contract.
ONE_WORD = ("design/frontend/stitch/confirmed/", "contracts/")
KIT = "tools/workshop-kit/"


def split(word):
    """The fields of a version in one word."""
    found = WORD.fullmatch(word)
    if not found:
        raise ValueError(f"{word!r} is no version like 1.5.0-dev.1+what-changed")
    return {name: part for name, part in zip(FIELDS, found.groups(), strict=True) if part}


def closed(record):
    """A record in a form of the kit that allows no field of ours: it holds the number alone."""
    return str(record.get("$schema", "")).startswith(KIT)


def joined(record):
    """The version of a record in one word; None when it has none."""
    number = next((record[k] for k in ("version", "manifestVersion") if isinstance(record.get(k), str)), None)
    if number is None:
        return None
    stage, note = record.get("versionStage"), record.get("versionNote")
    return number + (f"-{stage}" if stage else "") + (f"+{note}" if note else "")


def with_version(record, word):
    """The same record with this version; its three fields stand together, at the place of version."""
    out = {}
    for name, value in ({"version": None} | record if "version" not in record else record).items():
        if name == "version":
            out |= split(word)
        elif name not in FIELDS:
            out[name] = value
    return out


def depth(text, end):
    """How many objects and lists are open at this place of a JSON text (words in quotes do not count)."""
    level, quoted, escaped = 0, False, False
    for sign in text[:end]:
        if quoted:
            quoted, escaped = escaped or sign != '"', not escaped and sign == "\\"
        elif sign == '"':
            quoted = True
        else:
            level += (sign in "{[") - (sign in "}]")
    return level


def place(text):
    """Where the version of the record itself stands in its text, not one deeper inside."""
    return next((one for one in HERE.finditer(text) if depth(text, one.start()) == 1), None)


def put(text, word, three=True):
    """The JSON text with this version. Every other sign stays. three=False: a file that keeps the one word."""
    found = place(text)
    if not found:
        raise ValueError("the text has no version of its own")
    if three:
        before = re.search(r"\s*$", text[: found.start()])[0]
        gap = found["gap"] or found["gap2"] or "," + (before if "\n" in before else " ")
        new = gap.join(f'"{name}"{found["colon"]}"{part}"' for name, part in split(word).items())
        new = new.replace('"version"', f'"{found["field"]}"', 1)
    else:
        new = f'"{found["field"]}"{found["colon"]}"{word}"'
    return text[: found.start()] + new + text[found.end() :]


def put_day(text, day):
    """The JSON text with this day of the last change; a record without the field stays as it is."""
    for one in re.finditer(r'"updatedOn"(\s*:\s*)"[^"\\]*"', text):
        if depth(text, one.start()) == 1:
            return f'{text[: one.start()]}"updatedOn"{one[1]}"{day}"{text[one.end() :]}'
    return text


def signed(record):
    """The Developer signed this record: approvals names them with a day."""
    return any(isinstance(one, dict) and one.get("name") == "Adi-Mudi" and one.get("date") for one in record.get("approvals") or [])


def problems(name, record):
    """The fields of the version hold what they are for, and nothing else."""
    if name.startswith(ONE_WORD) or not isinstance(record, dict) or not isinstance(record.get("version"), str):
        return []
    number, stage, note = (record.get(field) for field in FIELDS)
    out = []
    if "signed" in str(record.get("owner")).lower() and not signed(record):
        out.append(f"{name}: owner says signed; a signature stands in approvals, with its name and its day")
    if not NUMBER.fullmatch(number):
        out.append(f'{name}: version is {number!r}; it holds the number only, like "1.5.0"; the words go into versionNote')
    if stage is not None and not (isinstance(stage, str) and STAGE.fullmatch(stage)):
        out.append(f'{name}: versionStage is {stage!r}; it holds only the counter of a work branch, like "dev.1"')
    if closed(record):
        return out
    if note is not None and not (isinstance(note, str) and NOTE.fullmatch(note) and not NUMBER.match(note)):
        out.append(f'{name}: versionNote is {note!r}; it names what changed, like "payment-exit-rule"')
    names = [field for field in record if field in FIELDS]
    first = list(record).index("version")
    if list(record)[first : first + len(names)] != names or names != [field for field in FIELDS if field in record]:
        out.append(f"{name}: version, versionStage and versionNote stand directly one after the other")
    return out


def read(text):
    return joined(json.loads(text))
