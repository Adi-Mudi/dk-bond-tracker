"""The finished TEST app is the real app but for a short list of differences, and each of these is looked at itself
(FEAT-236 XC-10). Every test plants one difference that READER-13 or Android's tools could bring."""

import importlib.util
import re
import struct
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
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


def hide(drawing, more):
    """This text behind the last word of a binary XML file, with every length right, so that Android reads the file as before."""
    more += bytes(-len(more) % 4)
    words, whole = struct.unpack_from("<I", drawing, 12)[0], len(drawing) + len(more)
    head = drawing[:4] + struct.pack("<I", whole) + drawing[8:12] + struct.pack("<I", words + len(more))
    return head + drawing[16 : 8 + words] + more + drawing[8 + words :]


@pytest.mark.parametrize("more", ["a hidden sentence".encode("utf-16-le"), b"key\0is\0abcd", b"hidden"])
@pytest.mark.parametrize(
    "file, said",
    [
        ("res/d.xml", "the icon of the TEST app is not its source: it also holds"),
        ("res/m.xml", "the mark on the icon is not its source: it also holds"),
        ("res/b.png", "that nothing uses holds words"),
    ],
)
def test_FEAT236_XC10_TC65_no_word_hides_between_zero_bytes(tmp_path, capsys, file, said, more):
    """READER-25: a sentence in UTF-16 and short words between zero bytes were accepted in each of these files."""
    small = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108000000003a7e9b55")
    change = {file: small + more if file.endswith("png") else hide(FILES[file], more)}
    good, out = tell(tmp_path, capsys, change=change)
    assert not good and said in out, out


def element(drawing, old, new):
    """The same file, and the element with the name number old has the name number new."""
    at, out = struct.unpack_from("<H", drawing, 2)[0], bytearray(drawing)
    while at < len(drawing):
        kind, _, size = struct.unpack_from("<HHI", drawing, at)
        if kind == 0x0102 and struct.unpack_from("<I", drawing, at + 20)[0] == old:
            out[at + 20 : at + 24] = struct.pack("<I", new)
        at += size
    return bytes(out)


def whole(drawing, more):
    """One piece more at the end, and the length of the file says so."""
    return drawing[:4] + struct.pack("<I", len(drawing) + len(more)) + drawing[8:] + more


PIECE = struct.pack("<HHI", 0x0180, 8, 16) + b"\xde\xad\xbe\xef" * 2
NAMES = {one: n for n, one in enumerate(check.sys.modules["compare_built_apps"].strings_of(MARK[8:]))}


@pytest.mark.parametrize(
    "drawing, said",
    [
        (MARK + PIECE, "something stands behind it"),
        (b"\x03\0", "it is no drawing"),  # shorter than its own head
        (whole(MARK, b"\x80\x01\x08\0\xff\xff\0\0"), "it is no drawing"),  # a piece longer than the file
        (element(MARK, NAMES["path"], 99), "it is no drawing"),  # a word that is not there
        (MARK.replace(b"path\0", b"evil\0"), "it also holds 'evil'"),  # too short for the search
        (element(MARK, NAMES["path"], NAMES["vector"]), "it is made of"),  # only words of the source
        (whole(MARK, b"\x04\x01" + PIECE[2:]), "it is made of"),  # a kind of piece that no drawing has
    ],
)
def test_FEAT236_XC10_TC65_the_mark_is_made_as_its_source(drawing, said):
    compare = check.sys.modules["compare_built_apps"]
    assert compare.not_from(compare.MARK_SOURCE, MARK) is None
    assert said in compare.not_from(compare.MARK_SOURCE, drawing)


def test_FEAT236_XC10_TC65_what_stands_beside_a_known_word_makes_no_new_one():
    compare = check.sys.modules["compare_built_apps"]
    assert compare.words_in(b"abc\0path\0def", {"path"}) == set()
    assert compare.words_in(b"abc\0def", {"path"}) == {"abcdef"}


@pytest.mark.parametrize("level", ["78da6360000000020001", "789c6360000000020001"])
def test_FEAT236_XC10_TC65_the_smallest_picture_in_the_place_of_the_unused_one_passes(tmp_path, capsys, level):
    """One grey point, packed in two ways: its parts have names, and a byte beside a name can look like a letter."""
    packed = b"IDAT" + bytes.fromhex(level)
    picture = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108000000003a7e9b550000000a") + packed
    picture += struct.pack(">I", zlib.crc32(packed)) + bytes.fromhex("0000000049454e44ae426082")
    good, out = tell(tmp_path, capsys, change={"res/b.png": picture})
    assert good, out


def whole_pair(mine=(), yours=(), files=None, dense=None):
    """What is refused between the resources of both apps, with these values more in the real app and in the TEST app."""
    compare = check.sys.modules["compare_built_apps"]
    both = [built.resources_of(REAL, mine, dense=dense)[0], built.resources_of(TEST, yours, dense=dense)[0]]
    tables = [compare.Table(one.pop("resources.arsc")) for one in both]
    return compare.resource_differences(*tables, *({**one, **(files or {})} for one in both))[0]


def test_FEAT236_XC10_TC65_the_icon_and_its_forms_are_looked_at_in_both_apps():
    mark, one_colour = "drawable/ic_launcher_mark_test", "drawable/ic_launcher_monochrome"
    assert whole_pair() == []
    assert f"resources.arsc: the real app has {mark}" in whole_pair(mine={mark: "res/m.xml"})
    assert whole_pair(yours={one_colour: None}) == [], "Android's tool can also leave the unused form out"
    assert "the mark on the icon is not its source: it is no drawing" in " ".join(whole_pair(yours={mark: "#FFFFFF"}))
    picture = {"mipmap/ic_launcher": "res/old.png"}  # a picture for older phones stands beside the drawing
    assert whole_pair(dense=picture, files={"res/old.png": b"the same picture"}) == []


def test_FEAT236_XC10_TC67_the_start_and_the_end_of_the_hints_are_compared_too(tmp_path, capsys):
    place, good = "assets/dexopt/baseline.prof", built.hints(CODE)
    for other in (b"PRO" + good[3:], good[:-2]):  # another start; an end that is cut off
        fine, out = tell(tmp_path, capsys, change={place: other})
        assert not fine and f"{place} is not the same" in out, out
    text = zlib.decompress(good[17:])
    less = zlib.compress(text, 0)  # another sum can need more or less room when it is packed
    fine, out = tell(tmp_path, capsys, change={place: good[:9] + struct.pack("<2I", len(text), len(less)) + less})
    assert fine, out


def test_FEAT236_XC10_TC65_a_real_file_of_android_holds_no_chance_word():
    """The icon that GitHub built for the released app, and the same one with every other number that Android can give."""
    compare = check.sys.modules["compare_built_apps"]
    for name, source in (("released icon", 0), ("real icon", 0), ("test icon", 1)):
        for n in range(0x200):
            number = {one: 0x7F060000 + 0x10000 * (n % 4) + n for one in built.ICON_FILES[name]["numbers"]}
            assert compare.not_from(compare.ICON_SOURCES[source][1], built.icon_file(name, number, compare.MARK)) is None, (name, n)
    assert compare.not_from(compare.MARK_SOURCE, MARK) is None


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


def test_FEAT236_XC10_TC65_the_spec_names_the_limits_in_the_words_of_the_program():
    """A short hidden word or another colour is not seen: the spec promises no more than the head of the program (#705)."""
    words = (ROOT / "config/scripts/compare_built_apps.py").read_text(encoding="utf-8").split('"""')[1]
    limits = re.search(r"Each of these files holds only.*?words of the source", " ".join(words.split()))[0]
    spec = (ROOT / "docs/specs/FEAT-236.json").read_text(encoding="utf-8")
    rule = next(line for line in spec.splitlines() if line.strip().startswith('["FEAT-236.XC-10", '))
    assert limits in rule
    assert "elements and words" not in rule
