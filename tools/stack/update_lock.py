"""Writes the component list and the SHA-256 of every locked stack file into docs/stack/lock-record.json.
CI files are not locked here, because other steps change them; check_stack.py compares their versions instead.
Run after an approved stack change and raise the record's version. tools/versioning/check_locks.py verifies the result."""
import glob, json, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "versioning"))
from check_locks import file_hash  # noqa: E402

os.chdir(ROOT)
FILES = ["docs/stack/stack-register.json", "docs/stack/decision-matrix.json", "docs/stack/licences.json", "docs/stack/compatibility.json",
         "docs/stack/engine-spike.json"] + sorted(f for f in glob.glob("docs/adr/[0-9][0-9][0-9][0-9]-*.json") if os.path.basename(f) >= "0005") + [
         "apps/backend/requirements.txt", "apps/backend/requirements.lock", "apps/backend/requirements-dev.txt",
         "apps/backend/requirements-dev.lock", "apps/backend/requirements-android.lock",
         "apps/backend/constraints-android.txt", "apps/backend/pyproject.toml", "apps/frontend/pubspec.yaml", "apps/frontend/pubspec.lock", "apps/frontend/android/app/gradle.lockfile",
         "apps/frontend/.flutter-version", "apps/frontend/android/app/build.gradle.kts", "apps/frontend/android/settings.gradle.kts",
         "apps/frontend/android/gradle/libs.versions.toml",
         "apps/frontend/android/gradle/wrapper/gradle-wrapper.properties", "config/scripts/build_android.sh", "config/scripts/verify_release.sh",
         "config/settings/security/app-fingerprint.txt",
         "apps/frontend/android/gradle/verification-metadata.xml", "config/scripts/check_supply_chain.py", "config/scripts/complete_sbom.py",
         "config/scripts/make_notice.py", "config/settings/security/gitleaks-apk.toml",
         "apps/backend/python-android.sha256", "db/.liquibase-version",
         *sorted(glob.glob("apps/frontend/assets/fonts/*"))]
P = "docs/stack/lock-record.json"
d = json.load(open(P, encoding="utf-8"))
reg = json.load(open("docs/stack/stack-register.json", encoding="utf-8"))
d["kind"] = "lock_record"
d["components"] = [{k: c[k] for k in ("id", "name", "version", "licence", "decision", "support_end")} for c in reg["components"]]
d["records"] = [{"path": f, "sha256": file_hash(f)} for f in FILES]
with open(P, "w", encoding="utf-8") as f:
    f.write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
print("locked files:", len(FILES))
