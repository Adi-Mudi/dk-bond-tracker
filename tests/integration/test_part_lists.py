"""No part of other people comes in unseen: one plant for each way and each spelling (kit points 1.5, 9.6 and 13.1)."""

import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("part_lists", ROOT / "tools/stack/part_lists.py")
tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tool)

APP, ENGINE, NODE = (
    "apps/frontend/pubspec.yaml",
    "apps/backend/requirements.txt",
    "config/settings/api-tools/package.json",
)
UPPER, INNER = "apps/frontend/android/build.gradle.kts", "apps/frontend/android/app/build.gradle.kts"
CATALOG, FLOW = "apps/frontend/android/gradle/libs.versions.toml", ".github/workflows/a.yml"
DEPS = "dependencies:\n  flutter:\n    sdk: flutter\n"


@pytest.mark.parametrize(
    ("file", "text", "key", "version"),
    [
        (APP, DEPS + "  evil: 1.0.0  # why\n", ("pub", "evil"), "1.0.0"),
        (APP, DEPS + "  evil:\n    git:\n      url: https://a.b/evil\n", ("pub", "evil"), "git: url: https://a.b/evil"),
        (APP, DEPS + "  evil:\n    path: ../evil\n", ("pub", "evil"), "path: ../evil"),
        (
            APP,
            DEPS + "  evil: {hosted: https://a.b, version: 1.0.0}\n",
            ("pub", "evil"),
            "{hosted: https://a.b, version: 1.0.0}",
        ),
        (APP, DEPS + "  evil:\n", ("pub", "evil"), ""),
        (APP, DEPS + "\ndependency_overrides:\n  evil: 2.0.0\n", ("pub", "evil"), "2.0.0"),
        (ENGINE, "evil==1.0 \\\n    --hash=sha256:a\n", ("pypi", "evil"), "1.0"),
        (ENGINE, "evil[fast]>=1.0; python_version > '3'\n", ("pypi", "evil"), ">=1.0"),
        (ENGINE, "evil @ https://a.b/evil.whl\n", ("pypi", "evil"), "https://a.b/evil.whl"),
        (ENGINE, "git+https://a.b/evil\n", ("pypi", "git+https://a.b/evil"), "git+https://a.b/evil"),
        (ENGINE, "-e ./evil\n", ("pypi", "./evil"), "-e ./evil"),
        ("apps/backend/requirements-new.txt", "evil\n", ("pypi", "evil"), ""),
        ("apps/backend/pyproject.toml", '[project]\ndependencies = ["evil>=1"]\n', ("pypi", "evil"), ">=1"),
        ("apps/backend/pyproject.toml", '[build-system]\nrequires = ["evil"]\n', ("pypi", "evil"), ""),
        (NODE, '{"dependencies": {"left-pad": "1.3.0"}}', ("npm", "left-pad"), "1.3.0"),
        (NODE, '{"devDependencies": {"left-pad": "git+ssh://a"}}', ("npm", "left-pad"), "git+ssh://a"),
        ("tools/new/package.json", '{"dependencies": {"left-pad": "1.3.0"}}', ("npm", "left-pad"), "1.3.0"),
        (INNER, 'implementation("g.a:b:1.0")', ("gradle", "g.a:b"), "1.0"),
        (INNER, "api 'g.a:b:1.+'", ("gradle", "g.a:b"), "1.+"),
        (INNER, 'implementation(platform("g.a:bom:5.3.0"))', ("gradle", "g.a:bom"), "5.3.0"),
        (INNER, 'implementation(group = "g.a", name = "b", version = "1.0")', ("gradle", "g.a:b"), "1.0"),
        (INNER, "compile group: 'g.a', name: 'b', version: '1.0'", ("gradle", "g.a:b"), "1.0"),
        (INNER, 'implementation("g.a:b")', ("gradle", "g.a:b"), ""),
        (INNER, 'implementation(files("libs/evil.jar"))', ("gradle", "libs/evil.jar"), "a file"),
        (UPPER, 'classpath("com.evil:plug:1.0.0")', ("gradle", "com.evil:plug"), "1.0.0"),
        (UPPER, 'id("com.evil") version "1.0" apply false', ("gradle", "com.evil"), "1.0"),
        (UPPER, "id 'com.evil' version '1.0'", ("gradle", "com.evil"), "1.0"),
        (UPPER, 'kotlin("kapt") version "2.0"', ("gradle", "org.jetbrains.kotlin.kapt"), "2.0"),
        (UPPER, 'apply(plugin = "com.evil")', ("gradle", "com.evil"), ""),
        (UPPER, 'apply(from = "https://a.b/evil.gradle")', ("gradle", "https://a.b/evil.gradle"), "a script file"),
        ("apps/frontend/android/new/build.gradle", "api 'g.a:b:1.0'", ("gradle", "g.a:b"), "1.0"),
        (CATALOG, '[libraries]\nx = {module = "g.a:b", version = "1.0"}', ("gradle", "g.a:b"), "1.0"),
        (
            CATALOG,
            '[versions]\nv = "1.0"\n[libraries]\nx = {group = "g.a", name = "b", version.ref = "v"}',
            ("gradle", "g.a:b"),
            "1.0",
        ),
        (CATALOG, '[libraries]\nx = "g.a:b:1.0"', ("gradle", "g.a:b"), "1.0"),
        (CATALOG, '[libraries]\nx = {module = "g.a:b"}', ("gradle", "g.a:b"), ""),
        (CATALOG, '[plugins]\nx = "com.evil:1.0"', ("gradle", "com.evil"), "1.0"),
        (FLOW, "      - uses: evil/action/part@abc123 # v1.2.3\n", ("action", "evil/action"), "v1.2.3"),
        (FLOW, "        uses: evil/action@main\n", ("action", "evil/action"), "main"),
        (FLOW, "    container: evil:3\n", ("image", "evil"), "evil:3"),
        (
            "apps/frontend/android/app/libs/evil.aar",
            "",
            ("file", "apps/frontend/android/app/libs/evil.aar"),
            "a file in the project",
        ),
        (
            "config/scripts/security.sh",
            "  fetch newtool newtool.tgz https://github.com/a/newtool/releases/download/v1.2.3/n.tgz \\\n    abc\n",
            ("download", "newtool"),
            "1.2.3",
        ),
        (
            "config/scripts/a.sh",
            "V=1.2.3; W=2\ncurl -o x https://a.b/newtool-$V.war\n",
            ("download", "newtool"),
            "1.2.3",
        ),
        ("config/scripts/a.sh", "curl -fsSL https://get.newtool.dev | sh\n", ("download", "get.newtool.dev"), ""),
        (
            "config/scripts/a.sh",
            "wget https://raw.githubusercontent.com/a/newtool/main/run\n",
            ("download", "newtool"),
            "",
        ),
        ("config/scripts/a.sh", "docker pull a/newtool:3\n", ("download", "newtool"), ""),
        ("config/scripts/a.sh", "IMAGE=ghcr.io/a/newtool:3.1@sha256:ab\n", ("download", "newtool"), "3.1"),
        ("config/scripts/a.sh", "pip install newtool==1.0 -r x.lock\n", ("download", "newtool"), "1.0"),
        ("config/scripts/a.sh", "npx --yes @a/newtool@2 lint x.yaml\n", ("download", "@a/newtool"), "2"),
        ("config/scripts/a.sh", "sudo apt-get install -y newtool\n", ("download", "newtool"), ""),
        ("Makefile", "\tgo install github.com/a/newtool@v1.2.3\n", ("download", "newtool"), "1.2.3"),
        (FLOW, "        run: curl -fsSL -o x https://a.b/newtool-1.2.zip\n", ("download", "newtool"), "1.2"),
        (FLOW, "  URL: https://github.com/a/newtool/releases/download/v1.2.3/n\n", ("download", "newtool"), "1.2.3"),
        (
            ".devcontainer/devcontainer.json",
            '{"postCreateCommand": "npm install -g newtool"}',
            ("download", "newtool"),
            "",
        ),
        ("tools/new.py", 'load("https://a.b/newtool-1.2.jar")\n', ("download", "newtool"), "1.2"),
    ],
)
def test_a_part_is_seen_in_every_spelling(file, text, key, version):
    assert tool.parts([file], lambda _: text)[key] == version


def test_what_is_no_part_is_no_part():
    texts = {
        APP: DEPS + "\nflutter:\n  assets: 1\n",
        ENGINE: "# evil==1.0\n-r other.txt\n--no-binary x\n",
        UPPER: '// classpath("com.evil:plug:1.0.0")\nmaven { url = uri("https://a.b/c") }\n',
        FLOW: "      - uses: ./.github/actions/ours\n",
        "config/scripts/a.sh": "# curl https://a.b/x.zip\npip install --require-hashes -r a.lock\ncurl -s -o /dev/null https://a.b\ncurl http://127.0.0.1:5000/x\ncurl https://github.com/$1/x\n",
        "tools/a.py": 'page = "https://a.b/docs"\n',
        "legacy/pubspec.yaml": "dependencies:\n  evil: 1.0.0\n",
    }
    assert tool.parts(texts, texts.get) == {}


def test_two_versions_of_one_action_are_both_told():
    texts = {FLOW: "- uses: a/b@1 # v1\n", ".github/workflows/b.yml": "- uses: a/b@2 # v2\n"}
    assert tool.parts(texts, texts.get) == {("action", "a/b"): "v1 and v2"}


def test_our_own_files_are_read():
    files = [APP, ENGINE, NODE, UPPER, INNER, CATALOG]
    found = tool.parts(files, lambda name: (ROOT / name).read_text(encoding="utf-8"))
    names = {name for _, name in found}
    assert {"http", "flask", "@stoplight/prism-cli", "com.android.application"} <= names
    assert len([one for one in found if one[0] == "pub"]) == len(
        re.findall(r"(?m)^  (?!sdk:)\w+: \^?\d", (ROOT / APP).read_text(encoding="utf-8"))
    )
