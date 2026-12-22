"""The release adds a complete parts list and a notice made from the app file itself."""

import gzip
import importlib.util
import io
import json
import zipfile
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "config/scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sbom, notice = load("complete_sbom"), load("make_notice")


def bom(tmp_path, components):
    path = tmp_path / "p.cdx.json"
    path.write_text(
        json.dumps({"metadata": {"component": {"bom-ref": "app", "name": "dk-bond-tracker"}}, "components": components})
    )
    return path


def test_parts_list_gets_supplier_author_checksums_and_relations(tmp_path, monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1766400000")
    path = bom(
        tmp_path,
        [
            {"bom-ref": "a", "name": "flask", "version": "3.1.3", "purl": "pkg:pypi/flask@3.1.3"},
            {"bom-ref": "b", "name": "http", "version": "1.7.0", "purl": "pkg:pub/http@1.7.0"},
            {"bom-ref": "c", "name": "/pubspec.lock", "type": "file"},
        ],
    )
    sbom.main(str(path))
    out = json.loads(path.read_text())
    assert out["metadata"]["timestamp"] == "2025-12-22T10:40:00Z"
    assert out["metadata"]["authors"] == [{"name": "DK Bond Tracker project"}]
    assert [c["name"] for c in out["components"]] == ["flask", "http"]
    assert all(c["supplier"]["name"] and c["hashes"] for c in out["components"])
    assert out["dependencies"] == [{"ref": "app", "dependsOn": ["a", "b"]}]


def test_part_without_checksum_fails(tmp_path):
    path = bom(tmp_path, [{"bom-ref": "a", "name": "flask", "version": "9.9.9", "purl": "pkg:pypi/flask@9.9.9"}])
    with pytest.raises(SystemExit, match="no checksum"):
        sbom.main(str(path))


def apk(tmp_path, with_licence=True):
    def inner(files):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for name, body in files.items():
                z.writestr(name, body)
        return buf.getvalue()

    site = {"flask/__init__.py": "", "flask-3.1.3.dist-info/METADATA": "x"}
    if with_licence:
        site["flask-3.1.3.dist-info/licenses/LICENSE.txt"] = "BSD-3-Clause text"
    path = tmp_path / "app.apk"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("assets/flutter_assets/NOTICES.Z", gzip.compress(b"Flutter notices"))
        z.writestr("assets/stdlib.zip", inner({"LICENSE.txt": "PSF licence"}))
        z.writestr("assets/sitepackages.zip", inner(site))
    return path


def test_notice_holds_flutter_python_and_package_licences(tmp_path):
    out = tmp_path / "NOTICE.txt"
    notice.main(str(apk(tmp_path)), str(out))
    text = out.read_text()
    assert "Flutter notices" in text and "PSF licence" in text and "BSD-3-Clause text" in text


def test_package_without_licence_fails(tmp_path):
    with pytest.raises(SystemExit, match="no licence file inside the app for: flask-3.1.3"):
        notice.main(str(apk(tmp_path, with_licence=False)), str(tmp_path / "NOTICE.txt"))
