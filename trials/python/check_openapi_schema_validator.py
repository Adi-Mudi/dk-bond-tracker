from openapi_schema_validator import OAS31Validator as Validator

RULES = {
    "type": "object",
    "required": ["isin", "amount"],
    "additionalProperties": False,
    "properties": {
        "isin": {"type": "string", "pattern": "^[A-Z]{2}[A-Z0-9]{9}[0-9]$"},
        "amount": {"type": ["integer", "null"], "minimum": 0},
    },
}


def use():
    check = Validator(RULES)
    found = 0
    for i in range(500):
        found += len(list(check.iter_errors({"isin": "INE000X07011" if i % 2 else "bad", "amount": i - 100})))
    return f"{found} mistakes found"
