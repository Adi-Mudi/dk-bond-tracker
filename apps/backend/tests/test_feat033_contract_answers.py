"""The contract names every refusal of the writes of Portfolio and Goals (engine plan, part 6)."""

import pytest
from contract_help import CONTRACTS, answer_place, checker, follow

OPENAPI = CONTRACTS / "openapi.yaml"


@pytest.mark.parametrize(
    ("operation", "status", "code"),
    [
        ("createPayment", 404, "notFound"),
        ("createPayment", 409, "conflict"),
        ("archiveGoal", 409, "conflict"),
        ("archiveGoal", 422, "validationError"),
        ("restoreGoal", 409, "conflict"),
        ("restoreGoal", 422, "validationError"),
        ("refreshBondFacts", 409, "conflict"),
    ],
)
def test_FEAT098_TC32_FEAT070_TC27_the_contract_names_each_refusal(operation, status, code):
    place = answer_place(operation, status)
    example = follow(OPENAPI, f"#{place.removesuffix('/schema')}")[1]["example"]
    assert (example["status"], example["code"]) == (status, code)
    checker(OPENAPI, place).validate(example)
