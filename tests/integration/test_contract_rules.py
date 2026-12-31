"""The planted mistakes of the contract check: the list is whole, and a program that misses one is told."""

import copy
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "config/scripts"))
import check_contract_rules as rules

OWN = rules.own_rules(rules.RULES.read_text(encoding="utf-8"))


def all_found():
    return {f"plant-{n:02}.json": {rule} for n, (rule, _, _) in enumerate(rules.PLANTS)}


def test_every_rule_has_a_planted_mistake():
    assert len(OWN) == 7
    assert rules.list_gaps(OWN, rules.PLANTS) == []
    assert rules.list_gaps(OWN | {"house-new"}, rules.PLANTS) == ["house-new has no planted mistake"]
    assert rules.list_gaps(OWN - {"house-kebab-paths"}, rules.PLANTS) == ["house-kebab-paths is no rule of ours any more"]
    assert "parser has no planted mistake" in rules.list_gaps(OWN, rules.PLANTS[:-1])


def test_every_plant_changes_the_good_contract_and_no_two_are_the_same():
    texts = rules.files()
    assert len(set(texts.values())) == len(texts) == len(rules.PLANTS) + 1
    assert json.loads(texts["good.json"]) == rules.good()


def test_a_missed_mistake_and_a_stopped_good_contract_are_told():
    assert rules.missed(all_found()) == []
    one_less = copy.deepcopy(all_found())
    one_less["plant-02.json"] = {"another-rule"}
    assert rules.missed(one_less) == ["house-kebab-paths does not stop: a capital letter"]
    assert rules.missed({**all_found(), "good.json": {"oas3-schema"}}) == ["the good contract is stopped by oas3-schema"]
    assert len(rules.missed({})) == len(rules.PLANTS)


@pytest.mark.parametrize(("severity", "code", "ends"), [(0, "x", 1), (1, "x", 1), (0, None, 0)])
def test_the_program_is_really_asked(tmp_path, severity, code, ends):
    """A false program: it stops every plant by its rule (code None), by a wrong rule, or only with a warning."""
    names = {f"plant-{n:02}.json": rule for n, (rule, _, _) in enumerate(rules.PLANTS)}
    said = json.dumps([{"code": code or rule, "severity": severity, "source": f"/x/{name}"} for name, rule in names.items()])
    program = tmp_path / "spectral"
    program.write_text(f"#!/bin/sh\ncat <<'END'\n{said}\nEND\nexit 1\n", encoding="utf-8")
    program.chmod(0o755)
    assert rules.main(["--spectral", str(program)]) == ends


def test_a_program_that_breaks_is_no_good_answer(tmp_path):
    program = tmp_path / "spectral"
    program.write_text("#!/bin/sh\nexit 2\n", encoding="utf-8")
    program.chmod(0o755)
    with pytest.raises(SystemExit, match="ended with 2"):
        rules.main(["--spectral", str(program)])


def test_contract_lint_runs_the_plants_with_the_same_rules_and_the_same_limit():
    text = (ROOT / ".github/workflows/contract-lint.yml").read_text(encoding="utf-8")
    steps = [step.get("run", "") for step in yaml.safe_load(text)["jobs"]["lint"]["steps"]]
    program = "config/settings/api-tools/node_modules/.bin/spectral"
    assert f"python3 -B config/scripts/check_contract_rules.py --spectral {program}" in steps
    assert f"{program} lint contracts/openapi.yaml --ruleset contracts/.spectral.yaml" in steps
    assert not re.search("fail-severity|continue-on-error", text)


def test_every_example_of_the_contract_is_compared_with_its_form(tmp_path):
    """The step of contract-lint reads the one example and the named ones; a wrong value in each kind stops it."""
    book = yaml.safe_load((ROOT / ".github/workflows/contract-lint.yml").read_text(encoding="utf-8"))
    step = next(s["run"] for s in book["jobs"]["lint"]["steps"] if s.get("name", "").startswith("Validate examples"))
    code = step.split("<<'PY'\n")[1].rsplit("PY", 1)[0]
    form = {"type": "object", "properties": {"code": {"type": "string"}}}
    (tmp_path / "contracts").mkdir()

    def ends(**shown):
        answer = {"content": {"application/json": {"schema": form, **shown}}}
        book = {"paths": {"/a": {"get": {"responses": {"200": answer}}}}, "components": {"responses": {"R": answer}}}
        (tmp_path / "contracts/openapi.yaml").write_text(yaml.safe_dump(book), encoding="utf-8")
        return subprocess.run([sys.executable, "-c", code], cwd=tmp_path, capture_output=True, text=True, check=False)

    assert "4 ok, 0 failed" in ends(example={"code": "a"}, examples={"b": {"value": {"code": "b"}}}).stdout
    assert "0 ok, 2 failed" in ends(example={"code": 1}).stdout
    assert "2 ok, 2 failed" in ends(examples={"a": {"value": {"code": "a"}}, "b": {"value": {"code": 1}}}).stdout
    assert ends(examples={"b": {"value": {"code": 1}}}).returncode == 1
