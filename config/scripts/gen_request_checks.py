import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = ROOT / "contracts/openapi.yaml"
OUT = ROOT / "apps/backend/src/shared/http/operations.json"
METHODS = ("get", "post", "patch", "put", "delete")
TEXT_ONLY = {"description", "example", "examples", "title", "x-data-class", "x-extensible-enum", "$schema", "$id"}
files = {}


def load(path):
    if path not in files:
        files[path] = yaml.safe_load(path.read_text(encoding="utf-8"))
    return files[path]


def follow(ref, base):
    name, _, inside = ref.partition("#")
    path = (base.parent / name).resolve() if name else base
    node = load(path)
    for step in filter(None, inside.split("/")):
        node = node[step.replace("~1", "/").replace("~0", "~")]
    return node, path


def plain(node, base, is_names=False):
    if isinstance(node, list):
        return [plain(one, base) for one in node]
    if not isinstance(node, dict):
        return node
    if "$ref" in node and not is_names:
        found, path = follow(node["$ref"], base)
        return plain(found, path) | plain({k: v for k, v in node.items() if k != "$ref"}, base)
    return {
        k: v.replace("\\d", "[0-9]")
        if k == "pattern" and not is_names
        else v
        if k in ("enum", "const") and not is_names
        else plain(v, base, k == "properties" and not is_names)
        for k, v in node.items()
        if is_names or k not in TEXT_ONLY
    }


def query_schema(parameters):
    query = [one for one in parameters if one["in"] == "query"]
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {one["name"]: one["schema"] for one in query},
        "required": sorted(one["name"] for one in query if one.get("required")),
    }


def build():
    operations = {}
    for item in load(CONTRACT)["paths"].values():
        for method in METHODS:
            if method not in item:
                continue
            operation = item[method]
            parameters = [plain(one, CONTRACT) for one in item.get("parameters", []) + operation.get("parameters", [])]
            row = {"query": query_schema(parameters)}
            if "requestBody" in operation:
                body = plain(operation["requestBody"], CONTRACT)
                row["body"] = body["content"]["application/json"]["schema"]
            operations[operation["operationId"]] = row
    return json.dumps(operations, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def main():
    text = build()
    if "--check" in sys.argv:
        fresh = OUT.is_file() and OUT.read_text(encoding="utf-8") == text
        print("request checks:", "current" if fresh else "STALE - run config/scripts/gen_request_checks.py")
        return 0 if fresh else 1
    OUT.write_text(text, encoding="utf-8")
    print(f"request checks written: {len(json.loads(text))} operations")
    return 0


if __name__ == "__main__":
    sys.exit(main())
