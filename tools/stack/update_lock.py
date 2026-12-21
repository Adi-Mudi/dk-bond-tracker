"""Writes the component list and the SHA-256 of every locked stack file into docs/stack/lock-record.json.
Run after an approved stack change and raise the record's version. tools/versioning/check_locks.py verifies the result."""
import glob, json, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "versioning"))
from check_locks import file_hash  # noqa: E402

os.chdir(ROOT)
FILES = ["docs/stack/stack-register.json", "docs/stack/decision-matrix.json", "docs/stack/licences.json", "docs/stack/compatibility.json",
         "docs/stack/engine-spike.json"] + sorted(f for n in range(5, 22) for f in glob.glob(f"docs/adr/{n:04d}-*.json")) + [
         "apps/backend/requirements.txt", "apps/backend/requirements.lock", "apps/backend/requirements-dev.txt",
         "apps/backend/requirements-dev.lock", "apps/backend/constraints-android.txt", "apps/frontend/pubspec.lock", "apps/frontend/.flutter-version"]
P = "docs/stack/lock-record.json"
d = json.load(open(P, encoding="utf-8"))
reg = json.load(open("docs/stack/stack-register.json", encoding="utf-8"))
d["kind"] = "lock_record"
d["components"] = [{k: c[k] for k in ("id", "name", "version", "licence", "decision", "support_end")} for c in reg["components"]]
d["records"] = [{"path": f, "sha256": file_hash(f)} for f in FILES]
with open(P, "w", encoding="utf-8") as f:
    f.write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
print("locked files:", len(FILES))
