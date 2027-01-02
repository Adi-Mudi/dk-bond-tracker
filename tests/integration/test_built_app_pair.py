"""The finished TEST app is the real app but for a short list of differences, and each of these is looked at itself
(FEAT-236 XC-10). Every test plants one difference that READER-13 or Android's tools could bring."""

import importlib.util
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "built_app_of_pairs", Path(__file__).with_name("test_built_app.py")
)
built = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(built)
REAL, TEST, DEV, check = built.REAL, built.TEST, built.DEV, built.check

FILES, NUMBER = built.resources_of(TEST)
LAUNCH = "drawable/launch_name"  # its number is another one in the TEST app, because the mark stands before it
CODE = built.java(NUMBER[LAUNCH])


def tell(tmp_path, capsys, **more):
    """(accepted?, what --pair printed); change: these files are other in the TEST app."""
    code = built.pair_of(tmp_path, **more)
    return code == 0, capsys.readouterr().out


def test_FEAT236_XC10_TC65_a_correct_pair_says_what_was_compared_and_what_is_other(
    tmp_path, capsys
):
    good, said = tell(tmp_path, capsys)
    assert good, said
    assert built.resources_of(REAL)[1][LAUNCH] != NUMBER[LAUNCH], "the number moved"
    files = len(FILES) + 5  # the manifest, the code twice, the hints, the engine
    assert f"{files} files of both apps were compared" in said
    assert (
        "other in the TEST app, and allowed: its id, its name, no one-colour form of its icon, "
        "numbers of the same resources, the mark on its icon, the sums of the Java code\n"
    ) in said
    assert "is the real app" not in said


def resources(more=(), package=None, texts=(), dense=None, files=None):
    return {**built.resources_of(TEST, more, package, texts, dense)[0], **(files or {})}


ICON, MARK = FILES["res/d.xml"], FILES["res/m.xml"]


@pytest.mark.parametrize(
    "change, said",
    [
        (
            {"classes.dex": built.java(NUMBER[LAUNCH], "noLockAtAll")},
            "classes.dex is not the same in the real app and the TEST app: 20 and 32 bytes; only in the TEST app: 'noLockAtAll'",
        ),
        ({"classes.dex": built.java(NUMBER["xml/share_paths"])}, "classes.dex is not"),
        ({"classes2.dex": CODE}, "classes2.dex is only in the TEST app"),
        ({"res/c.png": b"another name"}, f"the file of {LAUNCH}: "),
        ({"res/a.png": b"another sign"}, "the file of drawable/ic_launcher_foreground"),
        ({"res/z.xml": b"more"}, "res/z.xml is only in the TEST app"),
        ({"kotlin/more.txt": b"more"}, "kotlin/more.txt is only in the TEST app"),
        (
            {"assets/dexopt/baseline.prof": built.hints(CODE, b"Other")},
            "assets/dexopt/baseline.prof is not the same",
        ),
        (resources({"string/more": "more"}), "string/more is None and "),
        (
            resources({"color/ic_launcher_background": "#FF0000"}),
            "is (0, ('text', '#28595B'))",
        ),
        (
            resources({"style/LaunchTheme": ("@", "xml/share_paths")}),
            "style/LaunchTheme is",
        ),
        (resources(texts=["hidden"]), "only the TEST app has the text 'hidden'"),
        (resources(package=DEV), f"belongs to ['{REAL}'] and ['{DEV}']"),
        (
            {
                "res/d.xml": built.binary_xml(
                    NUMBER[built.SIGN[0]], NUMBER[built.SIGN[1]]
                )
            },
            "the icon is made of",
        ),
        (
            {"res/b.png": b"another sign in one colour" * 9},
            "the file of drawable/ic_launcher_monochrome",
        ),
        (
            {"res/e.xml": built.binary_xml(NUMBER["mipmap/ic_launcher"])},
            "xml/share_paths",
        ),
        (
            {"assets/dexopt/baseline.prof": built.hints(CODE) + b"more words"},
            "assets/dexopt/baseline.prof is not the same",
        ),
        ({"res/d.xml": ICON + b"more words"}, "the icon of the TEST app is not its"),
        ({"res/d.xml": ICON.replace(b"layer-list", b"more-words")}, "'more-words'"),
        ({"res/m.xml": MARK + b"more words"}, "the mark on the icon is not its"),
        ({"res/m.xml": MARK.replace(b"viewportWidth", b"and-more-word")}, "'and-more-word'"),
        ({"res/m.xml": b"no drawing"}, "the mark on the icon is not its"),
        (
            resources(dense={"drawable/ic_launcher_mark_test": "res/more.xml"}, files={"res/more.xml": b"more words"}),
            "the mark on the icon has 2 files",
        ),
        (
            resources(dense={"drawable/ic_launcher_monochrome": "res/more.png"}, files={"res/more.png": b"more words"}),
            "drawable/ic_launcher_monochrome has more files than in the real app",
        ),
        (
            {"res/b.png": b"more words"},
            "the file of drawable/ic_launcher_monochrome that nothing uses holds words",
        ),
    ],
)
def test_FEAT236_XC10_TC65_every_other_file_of_the_pair_is_compared(
    tmp_path, capsys, change, said
):
    """--pair looked only at lib/ and assets/: with another classes.dex or another picture it still said that the TEST app is
    the real app. Now the differing name is printed."""
    good, out = tell(tmp_path, capsys, change=change)
    assert not good and said in out, out


def test_FEAT236_XC10_TC65_the_parts_of_the_manifest_are_compared(tmp_path):
    """Names under which the app offers its parts carry its id; any other attribute is the same in both apps."""
    compare = check.sys.modules["compare_built_apps"]
    none = compare.Table(b"")

    def pair(left, right, element="provider"):
        return compare.manifest_differences(
            none, none, [(element, left)], [(element, right)]
        )

    place, version = compare.AUTHORITIES, compare.VERSION
    assert pair({place: f"{REAL}.share"}, {place: f"{TEST}.share"}) == ([], {"its id"})
    for other in (f"{REAL}.share", f"{DEV}.share", f"{TEST}.other"):
        assert pair({place: f"{REAL}.share"}, {place: other})[0], other
    exported = 0x01010010
    assert (
        "0x1010010 is 0 and 4294967295"
        in pair({exported: 0}, {exported: 0xFFFFFFFF})[0][0]
    )
    assert pair({version: "1.2"}, {version: "1.2-test"}, "manifest")[0] == []
    assert pair({version: "1.2"}, {version: "1.3-test"}, "manifest")[0]
    assert compare.manifest_differences(none, none, [("service", {})], [])[0]


@pytest.mark.parametrize("own_id, word", [(REAL, "release"), (TEST, "test")])
def test_FEAT236_XC10_TC66_the_java_code_holds_no_id_of_another_app(
    tmp_path, capsys, own_id, word
):
    """A real app with the id of the TEST app in its classes.dex passed, also with --lock --as release."""
    for foreign in {TEST, DEV} - {own_id}:
        code = {"classes.dex": built.java(1, foreign)}
        bad = built.finished(
            tmp_path, own_id, {built.LIBRARY: built.KNOWS}, change=code
        )
        assert check.main(["--lock", "--as", word, str(bad)]) == 1
        assert (
            f"classes.dex of {own_id} holds the id {foreign} of another app"
            in capsys.readouterr().out
        )
    code = {
        "classes.dex": built.java(1, own_id, f"{REAL}.MainActivity", f"{REAL}.testing")
    }
    good = built.finished(tmp_path, own_id, {built.LIBRARY: built.KNOWS}, change=code)
    assert check.main(["--lock", "--as", word, str(good)]) == 0


@pytest.mark.parametrize("at_the_start", [False, True])
def test_FEAT236_XC10_TC67_the_hints_differ_only_by_the_sum_of_the_java_code(
    tmp_path, capsys, at_the_start
):
    """assets/dexopt holds a sum of classes.dex, and that one is other in a correct pair: every correct pair was refused once."""
    place = "assets/dexopt/baseline.prof"

    def hints(code, *more):
        return {place: built.hints(code, *more, at_the_start=at_the_start)}

    real = built.java(built.resources_of(REAL)[1][LAUNCH])
    assert hints(real) != hints(CODE)
    good, said = tell(
        tmp_path, capsys, real={"change": hints(real)}, change=hints(CODE)
    )
    assert good and "the sums of the Java code" in said, said
    for bad in (
        hints(built.java(7)),
        hints(real),
        hints(CODE, b"Other"),
    ):  # of another code, of the other app, other words
        good, said = tell(tmp_path, capsys, real={"change": hints(real)}, change=bad)
        assert not good and f"ERROR {place}" in said
