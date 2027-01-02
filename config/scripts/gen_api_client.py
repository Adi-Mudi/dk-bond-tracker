"""Writes the app's API client from the contract (contracts/openapi.yaml). --check exits 1 when it is stale.

Output: engine_api.dart, and its test, which makes every call once with the contract's own examples.
Decision: docs/adr/0025-api-client-generator.json.
A shape the script does not know stops it; nothing is guessed."""

import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

import yaml

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = ROOT / "contracts/openapi.yaml"
OUT = ROOT / "apps/frontend/lib/core/network/generated/engine_api.dart"
TEST = ROOT / "apps/frontend/test/core/network/generated/engine_api_test.dart"
KEYWORDS = {"default", "in", "is", "new", "null", "true", "false", "switch", "class", "enum", "final", "const"}
ENUM_WORDS = KEYWORDS | {"values", "index", "name", "wire", "parse", "unrecognized"}
SIMPLE = {"string": "String", "integer": "int", "boolean": "bool", "number": "double"}
files: dict[Path, dict] = {}
cases: list[str] = []
classes: dict[str, str] = {}  # Dart name -> code
origin: dict[str, str] = {}  # Dart name -> the schema it came from


def load(path):
    if path not in files:
        files[path] = yaml.safe_load(path.read_text(encoding="utf-8"))
    return files[path]


def upper(text):
    return "".join(w[:1].upper() + w[1:] for w in re.split(r"[^A-Za-z0-9]+", text))


def word(value, taken=KEYWORDS):
    """A safe Dart name for a value of an enum or a field."""
    parts = [p for p in re.split(r"[^A-Za-z0-9]+", value) if p]
    name = parts[0][:1].lower() + parts[0][1:] + "".join(p[:1].upper() + p[1:] for p in parts[1:])
    return name + "_" if name in taken else "v" + name if name[0].isdigit() else name


def resolve(ref, base):
    file, _, pointer = ref.partition("#")
    path = (base.parent / file).resolve() if file else base
    node, name = load(path), None
    for key in filter(None, pointer.split("/")):
        node, name = node[key], key
    return node, path, upper(name or node["title"])


def shape(s, name, base, want_value=False):
    """(Dart type without ?, may be null, read, write); read and write make code from an expression that is not null."""
    if "$ref" in s:
        node, path, ref_name = resolve(s["$ref"], base)
        return shape(node, ref_name, path)
    if "oneOf" in s:
        rest = [x for x in s["oneOf"] if x.get("type") != "null"]
        if len(rest) != 1 or len(s["oneOf"]) != 2:
            sys.exit(f"{name}: oneOf with more than one real shape is not supported")
        kind, _, read, write = shape(rest[0], name, base)
        return kind, True, read, write
    types = s.get("type")
    types = [types] if isinstance(types, str) else list(types or [])
    nullable, types = "null" in types, [t for t in types if t != "null"]
    if len(types) != 1:
        sys.exit(f"{name}: no single type")
    if types[0] == "object":
        if s.get("additionalProperties", True) is not False or "properties" not in s:
            sys.exit(f"{name}: an open object is not supported")
        make_class(name, s, base)
        return name, nullable, lambda x: f"{name}.fromJson({x} as Map<String, dynamic>)", lambda x: f"{x}.toJson()"
    if types[0] == "array":
        kind, item_null, read, write = shape(s["items"], name + "Item", base)
        q = "?" if item_null else ""
        r = f"x == null ? null : {read('x')}" if item_null else read("x")
        w = f"x == null ? null : {write('x')}" if item_null else write("x")
        return (
            f"List<{kind}{q}>",
            nullable,
            lambda x: f"[for (final x in {x} as List<dynamic>) {r}]",
            lambda x: f"[for (final x in {x}) {w}]",
        )
    if "enum" in s:
        make_enum(name, [v for v in s["enum"] if v is not None], base)
        return name, nullable, lambda x: f"{name}.parse({x})", lambda x: f"{x}.wire"
    if types[0] == "number":
        return "double", nullable, lambda x: f"({x} as num).toDouble()", lambda x: x
    kind = SIMPLE[types[0]]
    return kind, nullable, lambda x: f"{x} as {kind}", lambda x: x


def claim(name, source):
    if origin.setdefault(name, source) != source:
        sys.exit(f"two different schemas want the Dart name {name}")
    return name not in classes


def make_enum(name, values, base):
    if not claim(name, f"{base}{values}"):
        return
    rows = "".join(f"  {word(v, ENUM_WORDS)}('{v}'),\n" for v in values)
    classes[name] = f"""enum {name} {{
{rows}  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const {name}(this.wire);
  final String wire;
  static {name} parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}}
"""


def make_class(name, s, base):
    if not claim(name, json.dumps(s, sort_keys=True, default=str)):
        return
    classes[name] = ""  # a shape may name itself
    needed = set(s.get("required", []))
    params, fields, reads, writes = [], [], [], []
    for key, p in s["properties"].items():
        kind, nullable, read, write = shape(p, name + upper(key), base)
        f, j = word(key), f"json['{key}']"
        if key in needed:
            q = "?" if nullable else ""
            params.append(f"required this.{f}")
            reads.append(f"{f}: {j} == null ? null : {read(j)}" if nullable else f"{f}: {read(j)}")
            writes.append(
                f"'{key}': {f} == null ? null : {write(f + '!')}"
                if nullable and write("x") != "x"
                else f"'{key}': {write(f)}"
            )
        elif nullable:
            # Left out and null mean different things in a partial change.
            kind, q = f"Sent<{kind}>", "?"
            params.append(f"this.{f}")
            reads.append(f"{f}: !json.containsKey('{key}') ? null : Sent({j} == null ? null : {read(j)})")
            inner = f"{f}!.value"
            writes.append(
                f"if ({f} != null) '{key}': "
                + (inner if write("x") == "x" else f"{inner} == null ? null : {write(inner + '!')}")
            )
        else:
            q = "?"
            params.append(f"this.{f}")
            reads.append(f"{f}: {j} == null ? null : {read(j)}")
            writes.append(f"if ({f} != null) '{key}': {write(f + '!') if write('x') != 'x' else f}")
        fields.append(f"  final {kind}{q} {f};\n")
    nl = ",\n        "
    classes[name] = f"""class {name} {{
  const {name}({{{", ".join(params)}}});

  factory {name}.fromJson(Map<String, dynamic> json) => {name}(
        {nl.join(reads)},
      );

{"".join(fields)}
  Map<String, dynamic> toJson() => {{
        {nl.join(writes)},
      }};
}}
"""


def dart_string(path):
    return "'" + re.sub(r"\{(\w+)\}", r"${Uri.encodeComponent(\1)}", path) + "'"


def sample(p):
    """A value for a parameter: (Dart code, text in the address)"""
    s = resolve(p["schema"]["$ref"], CONTRACT)[0] if "$ref" in p["schema"] else p["schema"]
    if "enum" in s:
        name = shape(p["schema"], upper(p["op"]) + upper(p["name"]), CONTRACT)[0]
        return f"{name}.{word(s['enum'][0], ENUM_WORDS)}", s["enum"][0]
    known = {"integer": ("5", "5"), "boolean": ("true", "true"), "number": ("9.6", "9.6")}
    return known.get(s["type"], ("'a b/c'", "a b/c"))


def case(path, shared, method, o, status, body_kind, good):
    """One call of the test: address, body and answer as the contract shows them."""
    call, query = [], {}
    for p in [*shared, *o.get("parameters", [])]:
        p = {**(resolve(p["$ref"], CONTRACT)[0] if "$ref" in p else p), "op": o["operationId"]}
        if p["in"] == "header":
            continue
        code, text = sample(p)
        call.append(f"{word(p['name'])}: {code}")
        if p["in"] == "path":
            path = path.replace("{" + p["name"] + "}", quote(text, safe=""))
        else:
            query[p["name"]] = text
    body = o["requestBody"]["content"]["application/json"] if body_kind else None
    if body:
        call.append(f"body: {body_kind}.fromJson(json({text_of(body['example'])}))")
    if any(p.get("name") == "If-Match" for p in o.get("parameters", [])):
        call.append("ifMatch: '7'")
    content = good.get("content")
    answer = text_of(content["application/json"]["example"]) if content else "null"
    go = f"api.{o['operationId']}({', '.join(call)})"
    value = f"(await {go}).value.toJson()" if content else f"{go}.then((_) => null)"
    return f"""  testWidgets('{o["operationId"]}', (_) => check(
    '{method.upper()}', {dart_text(path)}, {text_of(query)}, {text_of(body["example"]) if body else "null"}, {status}, {answer},
    (api) async => {value},
  ));
"""


def dart_text(text):
    return "'" + text.replace("\\", "\\\\").replace("'", "\\'").replace("$", "\\$") + "'"


def text_of(value):
    return dart_text(json.dumps(value, ensure_ascii=False, default=str))


def operation(path, shared, method, o):
    op, body_kind = o["operationId"], None
    name, args, query, extra = upper(op), [], [], []
    for p in [*shared, *o.get("parameters", [])]:
        if "$ref" in p:
            p = resolve(p["$ref"], CONTRACT)[0]
        if p["in"] == "header":
            if p["name"] == "If-Match":
                args.append(f"{'required ' * bool(p.get('required'))}String? ifMatch")
                extra.append("ifMatch: ifMatch")
            elif p["name"] == "Idempotency-Key":
                args.append("String? idempotencyKey")
                extra.append("idempotencyKey: idempotencyKey")
            else:
                sys.exit(f"{op}: unknown header {p['name']}")
            continue
        if p["in"] not in ("path", "query"):
            sys.exit(f"{op}: a parameter in {p['in']} is not known")
        kind, _, _, write = shape(p["schema"], name + upper(p["name"]), CONTRACT)
        var = word(p["name"])
        args.append(f"required {kind} {var}" if p.get("required") else f"{kind}? {var}")
        if p["in"] == "query":
            text = write(var) if p.get("required") or write("x") == "x" else write(var + "?")
            query.append(f"'{p['name']}': {text}")
    if query:
        extra.append("query: {" + ", ".join(query) + "}")
    if "requestBody" in o:
        kind, _, _, _ = shape(o["requestBody"]["content"]["application/json"]["schema"], name + "Request", CONTRACT)
        body_kind = kind
        need = o["requestBody"].get("required", False)
        args.append(f"required {kind} body" if need else f"{kind}? body")
        extra.append("body: body.toJson()" if need else "body: body?.toJson()")
    status, good = next((s, r) for s, r in o["responses"].items() if str(s)[0] in "23")
    if str(status)[0] == "3":
        return f"  // {op} is opened in the browser, not called by the app.\n"
    about = o.get("description", "")
    limit = re.search(r"Time limit (\d+ \w+)", about)
    if limit and limit[1] != "5 minutes":
        sys.exit(f"{op}: no time class for {limit[1]}")
    outside = re.search(r"Outside calls?: (?!none|no )", about)
    wait = "Wait.backup" if limit else "Wait.fetch" if outside else "Wait.read" if method == "get" else "Wait.save"
    call = ", ".join([f"'{method.upper()}'", dart_string(path), wait, *extra])
    params = "{" + ", ".join(sorted(args, key=lambda a: not a.startswith("required"))) + "}" if args else ""
    doc = "  /// " + re.sub(r"\s+", " ", o["summary"]).strip() + "\n"
    cases.append(case(path, shared, method, o, status, body_kind, good))
    if "content" not in good:
        return f"{doc}  Future<void> {op}({params}) => _client.send({call}, operation: '{op}', read: (_, _) {{}});\n"
    kind, _, read, _ = shape(good["content"]["application/json"]["schema"], name + "Answer", CONTRACT)
    return f"{doc}  Future<Answer<{kind}>> {op}({params}) => _client.send({call}, operation: '{op}', read: (json, etag) => Answer({read('json')}, etag: etag));\n"  # noqa: E501 - one line of a Dart file


api = load(CONTRACT)
operations = []
for path, item in api["paths"].items():
    if new := set(item) & {"head", "options", "trace"}:
        sys.exit(f"{path}: no call is written for {', '.join(sorted(new))}")
    for method in ("get", "post", "patch", "put", "delete"):
        if method in item:
            operations.append(operation(path, item.get("parameters", []), method, item[method]))
shape({"$ref": "./shared-conventions.json#/$defs/Problem"}, "Problem", CONTRACT)
BODY = f"""// Written by config/scripts/gen_api_client.py from contracts/openapi.yaml: do not edit.
// dart format off
import 'package:app/core/network/api_client.dart';

const contractVersion = '{api["info"]["version"]}';

/// All operations of the engine.
class EngineApi {{
  const EngineApi(this._client);

  final ApiClient _client;

{chr(10).join(operations)}}}

{chr(10).join(classes[k] for k in sorted(classes))}"""
TEST_BODY = f"""// Written by config/scripts/gen_api_client.py from contracts/openapi.yaml: do not edit.
// dart format off
import 'dart:convert';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/core/network/web_client.dart' as http;
import 'package:flutter_test/flutter_test.dart';

import '../web_double.dart';

Map<String, dynamic> json(String text) => jsonDecode(text) as Map<String, dynamic>;

/// An optional field that is null and one that is left out mean the same in an answer.
Object? bare(Object? x) => switch (x) {{
  Map<String, dynamic>() => {{for (final e in x.entries) if (e.value != null) e.key: bare(e.value)}},
  List<dynamic>() => [for (final e in x) bare(e)],
  _ => x,
}};

Future<void> check(String method, String path, String query, String? body, int status, String? answer, Future<Object?> Function(EngineApi) call) async {{
  late http.Request seen;
  final api = EngineApi(ApiClient(door: () => (port: 5000, nonce: 'key'), client: MockClient((request) async {{
    seen = request;
    return http.Response.bytes(utf8.encode(answer ?? ''), status);
  }})));
  final got = await call(api);
  expect(seen.method, method);
  expect(seen.url.toString().split('?').first, 'https://127.0.0.1:5000$path');
  expect(seen.url.queryParameters, json(query));
  expect(seen.headers['X-DKBT-Nonce'], 'key');
  expect(seen.headers.containsKey('Idempotency-Key'), method == 'POST' || method == 'PATCH');
  expect(seen.body.isEmpty ? null : jsonDecode(seen.body), body == null ? null : jsonDecode(body));
  expect(bare(got), answer == null ? null : bare(jsonDecode(answer)));
}}

void main() {{
{"".join(cases)}}}
"""  # noqa: E501 - text of a Dart file
if __name__ == "__main__":
    if "--check" in sys.argv:
        ok = all(f.exists() and f.read_text(encoding="utf-8") == text for f, text in ((OUT, BODY), (TEST, TEST_BODY)))
        print("api client:", "fresh" if ok else "stale: run config/scripts/gen_api_client.py")
        sys.exit(not ok)
    for f, text in ((OUT, BODY), (TEST, TEST_BODY)):
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    print(f"api client written: {len(operations)} operations, {len(classes)} types")
