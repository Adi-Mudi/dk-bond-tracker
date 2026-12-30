"""Did the makers really publish the packages we install? Verifies their signatures where the registry has them.

The checksum of a lock file says "the same file as last time"; a signature says who made it. Read from docs/security/origins.json:
  signed    package -> the GitHub project that signs it (PyPI attestations) or the key of the maker (Maven, PGP)
  unsigned  package -> why there is nothing to verify; when its maker signs one day, the check says so
Every package of the lock files stands in one of the two lists. npm verifies its own registry: `npm audit signatures`.

Usage: check_origin.py            offline: every locked package stands in the lists (make check)
       check_origin.py --verify   online: downloads each package and verifies it (needs gh, gpg and GH_TOKEN)
       check_origin.py --write    reads who signs each package today and writes the lists; a changed maker is read by a person
"""

import hashlib
import json
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ORIGINS = "docs/security/origins.json"
KEYS = "config/settings/security/maker-keys.asc"
PYTHON = ("requirements.lock", "requirements-dev.lock", "requirements-android.lock")
ANDROID = "apps/frontend/android/app/gradle.lockfile"
SUMS = "apps/frontend/android/gradle/verification-metadata.xml"
RING = "makers.gpg"
PUBLISH = "https://docs.pypi.org/attestations/publish/v1"
HOSTS = (
    "https://repo1.maven.org/maven2",
    "https://dl.google.com/dl/android/maven2",
    "https://storage.googleapis.com/download.flutter.io",
)
KEY_SERVER = "https://keyserver.ubuntu.com/pks/lookup?op=get&options=mr&search=0x"


def text(name):
    return (ROOT / name).read_text(encoding="utf-8")


def get(address):
    """The bytes at an address, or None when there is no such file."""
    for attempt in range(3):
        try:
            with urllib.request.urlopen(address, timeout=60) as answer:  # noqa: S310 - fixed https registry addresses
                return answer.read()
        except urllib.error.HTTPError as problem:
            if problem.code in (403, 404):
                return None
            if attempt == 2:
                raise
        except OSError:
            if attempt == 2:
                raise
    return None


def python_packages():
    """name -> version and the checksums of the lock files."""
    found = {}
    for lock in PYTHON:
        for block in re.split(r"(?m)^(?=[\w.-]+==)", text(f"apps/backend/{lock}"))[1:]:
            name, version = re.match(r"([\w.-]+)==([^\s;\\]+)", block).groups()
            sums = found.setdefault(name, (version, set()))[1]
            sums.update(re.findall(r"sha256:([0-9a-f]{64})", block))
    return found


def android_packages():
    """group:name -> version, for every package that goes into the app."""
    rows = re.findall(r"(?m)^([^:#\s]+:[^:]+):([^=]+)=", text(ANDROID))
    return dict(rows)


def list_gaps(origins, packages):
    signed, unsigned = origins["signed"], origins["unsigned"]
    out = [
        f"{name} is in no list of {ORIGINS}: run check_origin.py --write"
        for name in sorted(packages)
        if name not in signed | unsigned
    ]
    out += [f"{name} is in {ORIGINS}, but in no lock file" for name in sorted((signed | unsigned).keys() - packages)]
    out += [f"{name} is in both lists" for name in sorted(signed.keys() & unsigned.keys())]
    return out + [f"{name}: no reason why it is not signed" for name, why in sorted(unsigned.items()) if len(why) < 10]


def chosen(files):
    """The file that a Linux computer installs; without one the first file."""
    fits = [f for f in files if re.search(r"any\.whl$|(cp313-cp313|abi3)-manylinux\w*[\w.]*x86_64", f["filename"])]
    return (fits or files)[0]


def bundles(provenance):
    """PyPI's form (PEP 740) in the form that gh reads: publisher and lines of Sigstore bundles."""
    for one in provenance["attestation_bundles"]:
        lines = []
        for a in one["attestations"]:
            proof, envelope = a["verification_material"], a["envelope"]
            told = {
                "mediaType": "application/vnd.dev.sigstore.bundle.v0.3+json",
                "verificationMaterial": {
                    "certificate": {"rawBytes": proof["certificate"]},
                    "tlogEntries": proof["transparency_entries"],
                },
                "dsseEnvelope": {
                    "payload": envelope["statement"],
                    "payloadType": "application/vnd.in-toto+json",
                    "signatures": [{"sig": envelope["signature"]}],
                },
            }
            lines.append(json.dumps(told))
        yield one["publisher"], "\n".join(lines)


def of_python(name, version):
    """The file, its proof and the project that signs it (None: PyPI has no signature)."""
    files = json.loads(get(f"https://pypi.org/pypi/{name}/{version}/json") or b'{"urls": []}')["urls"]
    if not files:
        return None, None, None
    file = chosen(files)
    proof = get(f"https://pypi.org/integrity/{name}/{version}/{file['filename']}/provenance")
    for publisher, lines in bundles(json.loads(proof)) if proof else ():
        if publisher.get("kind") == "GitHub":
            return file, lines, publisher["repository"]
    return file, None, None


def verify_python(name, version, sums, maker, place):
    file, lines, now = of_python(name, version)
    if not maker:
        return [f"{name} {version}: {now} signs it now; move it to signed ({ORIGINS})"] if now else []
    if not lines:
        return [f"{name} {version}: the signature of {maker} is gone"]
    body = get(file["url"])
    if hashlib.sha256(body).hexdigest() not in sums:
        return [f"{name} {version}: {file['filename']} is not the file of our lock"]
    path, proof = place / file["filename"], place / f"{name}.jsonl"
    path.write_bytes(body)
    proof.write_text(lines, encoding="utf-8")
    call = [
        "gh",
        "attestation",
        "verify",
        str(path),
        "--bundle",
        str(proof),
        "--repo",
        maker,
        "--predicate-type",
        PUBLISH,
    ]
    for _ in range(3):  # the list of trusted signers comes from the internet; a short network error is tried again
        done = subprocess.run(call, capture_output=True, text=True, errors="replace", check=False)
        if not re.search("initialization may have failed|no valid Sigstore verifiers", done.stderr):
            break
    return [] if done.returncode == 0 else [f"{name} {version}: not signed by {maker}: {done.stderr.strip()[-200:]}"]


def android_files():
    """group:name:version -> the files that the build compares, the package itself first."""
    found = {}
    order = (".aar", ".jar", ".module", ".pom")
    for head, body in re.findall(r'(?s)<component (group="[^>]+)>(.*?)</component>', text(SUMS)):
        name = ":".join(re.findall(r'"([^"]+)"', head))
        files = re.findall(r'<artifact name="([^"]+)">\s*<sha256 value="([0-9a-f]{64})"', body)
        found[name] = sorted(files, key=lambda f: next((n for n, end in enumerate(order) if f[0].endswith(end)), 9))
    return found


def of_android(name, version, files):
    """The first file that the build compares, its checksum there, its bytes and its signature."""
    group, part = name.split(":")
    for file, checksum in files.get(f"{name}:{version}", [])[:1]:
        usual = f"{part}-{version}{Path(file).suffix}"  # the build may know the file under another name
        for address in (
            f"{h}/{group.replace('.', '/')}/{part}/{version}/{n}" for h in HOSTS for n in dict.fromkeys((file, usual))
        ):
            body = get(address)
            if body:
                return body, checksum, get(f"{address}.asc")
    return None, None, None


def key_of(signature, place):
    """The fingerprint of the key that made a signature; it says nothing about the signature being right."""
    path = place / f"{hashlib.sha256(signature).hexdigest()[:16]}.asc"
    path.write_bytes(signature)
    told = subprocess.run(
        ["gpg", "--homedir", str(place), "--list-packets", str(path)],
        capture_output=True,
        text=True,
        errors="replace",
        check=False,
    )
    found = re.search(r"issuer fpr v4 ([0-9A-F]{40})", told.stdout) or re.search(r"keyid ([0-9A-F]{16})", told.stdout)
    return found[1] if found else None


def verify_android(name, version, files, maker, place):
    body, checksum, signature = of_android(name, version, files)
    if not body:
        return [f"{name} {version}: {SUMS} or its registry has no file for it"]
    if hashlib.sha256(body).hexdigest() != checksum:
        return [f"{name} {version}: the file is not the one of {SUMS}"]
    if not maker:
        return [f"{name} {version}: it is signed now; move it to signed ({ORIGINS})"] if signature else []
    if not signature:
        return [f"{name} {version}: the signature is gone"]
    path = place / name.replace(":", "-")
    path.write_bytes(body)
    proof = path.with_name(f"{path.name}.asc")
    proof.write_bytes(signature)
    call = ["gpgv", "--status-fd", "1", "--keyring", str(place / RING), str(proof), str(path)]
    done = subprocess.run(call, capture_output=True, text=True, errors="replace", check=False)
    keys = re.findall(r"VALIDSIG ([0-9A-F]{40}).* ([0-9A-F]{40})", done.stdout)
    if done.returncode or not any(maker in key for pair in keys for key in pair):
        return [f"{name} {version}: not signed with the key {maker}"]
    return []


def make_keyring(place):
    call = ["gpg", "--homedir", str(place), "--dearmor", "--yes", "-o", str(place / RING), str(ROOT / KEYS)]
    subprocess.run(call, capture_output=True, check=True)


def verify(origins, python, android):
    signed = origins["signed"]
    with tempfile.TemporaryDirectory(prefix="origin-") as folder, ThreadPoolExecutor(8) as pool:
        place = Path(folder)
        place.chmod(0o700)
        make_keyring(place)
        files = android_files()
        jobs = [pool.submit(verify_python, n, v, sums, signed.get(n), place) for n, (v, sums) in sorted(python.items())]
        jobs += [pool.submit(verify_android, n, v, files, signed.get(n), place) for n, v in sorted(android.items())]
        return [one for job in jobs for one in job.result()]


def write(origins, python, android):
    """Who signs each package today; keys come from the key server and are kept in KEYS."""
    signed, unsigned, keys, files = {}, {}, {}, android_files()
    with tempfile.TemporaryDirectory(prefix="origin-") as folder:
        place = Path(folder)
        place.chmod(0o700)
        with ThreadPoolExecutor(8) as pool:
            of_pypi = pool.map(lambda n: (n, of_python(n, python[n][0])), sorted(python))
            of_maven = pool.map(lambda n: (n, of_android(n, android[n], files)), sorted(android))
            for name, (file, _, maker) in of_pypi:
                if maker:
                    signed[name] = maker
                else:
                    unsigned[name] = (
                        "PyPI has no signature of its makers" if file else "from Flet's index, which has no signatures"
                    )
            for name, (_, _, signature) in of_maven:
                key = key_of(signature, place) if signature else None
                if key:
                    signed[name] = key
                    keys.setdefault(key, None)
                else:
                    unsigned[name] = "its registry has no signature of this version"
        for key in keys:
            keys[key] = (get(KEY_SERVER + key) or b"").decode("ascii", "ignore")
    for name, key in list(signed.items()):
        if ":" in name and "PUBLIC KEY" not in keys[key]:
            del signed[name]
            unsigned[name] = f"signed with the key {key}, but no key server has it"
    changed = [
        f"{n}: {origins['signed'][n]} -> {signed.get(n)}"
        for n in origins["signed"]
        if n in signed | unsigned and signed.get(n) != origins["signed"][n]
    ]
    origins |= {"signed": dict(sorted(signed.items())), "unsigned": dict(sorted(unsigned.items()))}
    (ROOT / ORIGINS).write_text(json.dumps(origins, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (ROOT / KEYS).write_text("".join(keys[k] for k in sorted(keys) if "PUBLIC KEY" in keys[k]), encoding="utf-8")
    print(*(f"READ THIS, the maker changed: {one}" for one in changed), sep="\n", end="\n" if changed else "")


def main(argv):
    origins = json.loads(text(ORIGINS))
    python, android = python_packages(), android_packages()
    if "--write" in argv:
        write(origins, python, android)
        origins = json.loads(text(ORIGINS))
    found = list_gaps(origins, python.keys() | android.keys())
    if "--verify" in argv:
        found += verify(origins, python, android)
    print(*(f"ERROR {one}" for one in found), sep="\n", end="\n" if found else "")
    print(
        f"origin: {len(origins['signed'])} signed, {len(origins['unsigned'])} without a signature, {len(found)} problem(s)"
    )
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
