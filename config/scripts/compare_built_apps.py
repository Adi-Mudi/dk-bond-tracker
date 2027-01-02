"""Reads what Android's tools wrote into two finished apps and names every difference (ADR-0074, FEAT-236 XC-10).

check_built_app.py --pair calls it. Every file of both apps is compared, the manifest attribute by attribute and the resources by
their names. Only these differences are allowed, and each one is looked at itself:

  id         the id, the one permission that Android names after it, and the names under which an app offers its parts: each
             is the one of the real app with the id of the TEST app
  name       the name under the icon; the version of the TEST app ends with "-test"
  icon       the TEST app has the mark, and its icon is made of the sign and the mark; the real icon is made of the sign and its
             one-colour form, which nothing uses in the TEST app. Each of these files holds only the words of its source:
             five letters or more in a row, also with zero bytes between them. Not seen: another number, for example a
             colour of the mark; shorter words; a text that is packed, or made only of words of the source
  numbers    Android's tools number the resources, and the mark moves the numbers after it: another number is allowed only
             where the same resource stands behind it in both apps
  sums       the start and the hints of a .dex file hold its sum: everything else in the hints is the same
  time       a packed folder holds the time of its build: its files are compared one by one
"""

import io
import re
import struct
import zipfile
import zlib
from collections import Counter
from pathlib import Path

REAL_ID, TEST_ID = "com.dkbondtracker.app", "com.dkbondtracker.app.test"
NAME, LABEL, AUTHORITIES, VERSION = (
    0x01010003,
    0x01010001,
    0x01010018,
    0x0101021C,
)  # Android's numbers of these attributes
OWN_PERMISSION = ".DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION"
ICON, MARK, ONE_COLOUR = "mipmap/ic_launcher", "drawable/ic_launcher_mark_test", "drawable/ic_launcher_monochrome"
SIGN = {"color/ic_launcher_background", "drawable/ic_launcher_foreground"}
SOURCES = Path(__file__).resolve().parents[2] / "apps/frontend/android/app/src"
SHAPE = "res/mipmap-anydpi-v26/ic_launcher.xml"
ICON_SOURCES = (("real app", SOURCES / "main" / SHAPE), ("TEST app", SOURCES / "trial" / SHAPE))
MARK_SOURCE = SOURCES / "trial/res/drawable/ic_launcher_mark_test.xml"
# the parts of such a file: words, numbers, a namespace, an element, each with its start and end
PARTS_OF_XML = {0x0001, 0x0180, 0x0100, 0x0101, 0x0102, 0x0103}
PARTS_OF_PICTURE = {"IDAT", "IEND"}
EMPTY = 128  # Android's tool puts a file of at most 104 bytes in the place of a picture that nothing uses
STRINGS, IDS, START, TABLE, PACKAGE, TYPE, SPEC = 0x0001, 0x0180, 0x0102, 0x0002, 0x0200, 0x0201, 0x0202
UTF8 = 0x100
TEXT, NUMBERS = 0x03, (0x01, 0x02, 0x07, 0x08)  # the kinds of a value: a text, or the number of a resource or attribute
DEX = re.compile(r"classes\d*\.dex")
HINTS = re.compile(r"assets/dexopt/[^/]+\.profm?")
WORD = re.compile(rb"[\x20-\x7e]{5,}")


def length_at(data, at, wide):
    """A length as Android packs it, and the place after it."""
    size, high, step = (struct.unpack_from("<H", data, at)[0], 0x8000, 2) if wide else (data[at], 0x80, 1)
    if size & high:
        low = struct.unpack_from("<H", data, at + 2)[0] if wide else data[at + 1]
        return (size & (high - 1)) << (16 if wide else 8) | low, at + 2 * step
    return size, at + step


def strings_of(chunk):
    """The texts of a binary XML file or a resource table; a text with styles stands with them."""
    count, styled, flags, start, styles = struct.unpack_from("<5I", chunk, 8)
    out = []
    for n in range(count):
        at = start + struct.unpack_from("<I", chunk, 28 + 4 * n)[0]
        if flags & UTF8:
            size, at = length_at(chunk, length_at(chunk, at, False)[1], False)  # the length in letters, then in bytes
            out.append(chunk[at : at + size].decode("utf-8", "backslashreplace"))
        else:
            size, at = length_at(chunk, at, True)
            out.append(chunk[at : at + 2 * size].decode("utf-16-le", "backslashreplace"))
    for n in range(styled):
        at, spans = styles + struct.unpack_from("<I", chunk, 28 + 4 * (count + n))[0], []
        while struct.unpack_from("<I", chunk, at)[0] != 0xFFFFFFFF:
            name, first, last = struct.unpack_from("<3I", chunk, at)
            spans.append(f"<{out[name]} {first}-{last}>")
            at += 12
        out[n] += "".join(spans)
    return out


def chunks_in(data, at, end, name):
    """(kind, size of its head, the piece) of each piece of a file of Android's tools."""
    while at < end:
        kind, head, size = struct.unpack_from("<HHI", data, at)
        if size < 8 or at + size > end:
            raise ValueError(f"{name} is damaged")
        yield kind, head, data[at : at + size]
        at += size


def shape_of(manifest):
    """How the elements stand in one another: the kinds of the pieces, one after the other."""
    return [
        kind
        for kind, _, _ in chunks_in(manifest, 8, len(manifest), "AndroidManifest.xml")
        if kind not in (STRINGS, IDS)
    ]


def elements_in(manifest):
    """Every element of a binary AndroidManifest.xml with its attributes, by their Android number or else by their name."""
    if len(manifest) < 8 or struct.unpack_from("<H", manifest)[0] != 0x0003:
        raise ValueError("AndroidManifest.xml is no binary XML")
    words, ids, out = [], [], []
    for kind, _, chunk in chunks_in(
        manifest, struct.unpack_from("<H", manifest, 2)[0], len(manifest), "AndroidManifest.xml"
    ):
        if kind == STRINGS:
            words = strings_of(chunk)
        elif kind == IDS:
            ids = list(struct.unpack_from(f"<{(len(chunk) - 8) // 4}I", chunk, 8))
        elif kind == START:
            element, first, width, count = struct.unpack_from("<4xI3H", chunk, 16)
            given = {}
            for n in range(count):
                _, attribute, raw, kind_of, value = struct.unpack_from("<3I4sI", chunk, 16 + first + n * width)
                key = ids[attribute] if attribute < len(ids) else words[attribute]
                given[key] = words[raw] if raw != 0xFFFFFFFF else words[value] if kind_of[3] == TEXT else value
            out.append((words[element], given))
    return out


class Table:
    """resources.arsc: `names` gives each number its resource, `values` holds {(resource, device): its value}."""

    def __init__(self, data):
        self.names, self.values, self.packages, self.texts, flags = {}, {}, [], [], {}
        if not data:
            return
        kind, head, size = struct.unpack_from("<HHI", data)
        if kind != TABLE or size != len(data):
            raise ValueError("resources.arsc is no resource table")
        for kind, first, chunk in chunks_in(data, head, size, "resources.arsc"):
            if kind == STRINGS:
                self.texts = strings_of(chunk)
            elif kind == PACKAGE:
                self.read(chunk, first, flags)
            else:
                raise ValueError(f"resources.arsc has an unknown part {kind:#x}")
        for number, said in flags.items():
            if number in self.names:
                self.values[self.names[number], "flags"] = said
            elif said & 0x40000000:
                raise ValueError(f"resources.arsc has a public number without a resource: {number:#x}")

    def read(self, package, head, flags):
        own = struct.unpack_from("<I", package, 8)[0]
        self.packages.append(package[12:268].decode("utf-16-le").partition("\0")[0])
        pools = []
        for kind, size, chunk in chunks_in(package, head, len(package), "resources.arsc"):
            if kind == STRINGS:
                pools.append(strings_of(chunk))
            elif kind == SPEC:
                place, count = own << 24 | chunk[8] << 16, struct.unpack_from("<I", chunk, 12)[0]
                flags.update({place | n: said for n, said in enumerate(struct.unpack_from(f"<{count}I", chunk, size))})
            elif kind == TYPE:
                for n, at in self.places(chunk, size):
                    self.entry(own << 24 | chunk[8] << 16 | n, chunk, at, chunk[20:size], *pools[:2])
            else:
                raise ValueError(f"resources.arsc has an unknown part {kind:#x}")

    @staticmethod
    def places(chunk, head):
        """(number, place) of each resource of this type; Android has three ways to write the list."""
        flags, count, start = chunk[9], *struct.unpack_from("<2I", chunk, 12)
        if flags & 1:
            pairs = (struct.unpack_from("<2H", chunk, head + 4 * n) for n in range(count))
            return [(n, start + 4 * at) for n, at in pairs]
        if flags & 2:
            found = struct.unpack_from(f"<{count}H", chunk, head)
            return [(n, start + 4 * at) for n, at in enumerate(found) if at != 0xFFFF]
        found = struct.unpack_from(f"<{count}I", chunk, head)
        return [(n, start + at) for n, at in enumerate(found) if at != 0xFFFFFFFF]

    def entry(self, number, chunk, at, device, types, keys):
        size, flags, key = struct.unpack_from("<2HI", chunk, at)
        if flags & 8:  # the short form: the name, and the value in the place of it
            key, value, flags = size, self.value(flags >> 8, key), flags & 0xFF
        elif flags & 1:
            parent, count = struct.unpack_from("<2I", chunk, at + 8)
            inside = (struct.unpack_from("<I3xBI", chunk, at + size + 12 * n) for n in range(count))
            value = (("number", parent), *((("number", name), self.value(kind, data)) for name, kind, data in inside))
        else:
            value = self.value(*struct.unpack_from("<3xBI", chunk, at + size))
        name = f"{types[(number >> 16 & 0xFF) - 1]}/{keys[key]}"
        if self.names.setdefault(number, name) != name or (name, device) in self.values:
            raise ValueError(f"resources.arsc gives the name {name} twice")
        self.values[name, device] = (flags & ~8, value)

    def value(self, kind, data):
        return ("text", self.texts[data]) if kind == TEXT else ("number", data) if kind in NUMBERS else (kind, data)

    def by_name(self, value):
        """The value with the name of each resource in the place of its number."""
        if isinstance(value, tuple):
            if value[:1] == ("number",):
                return "resource", self.names.get(value[1], value[1])
            return tuple(self.by_name(one) for one in value)
        return value

    def named_in(self, data):
        """The resources whose number stands in this binary XML file."""
        found = (struct.unpack_from("<I", data, at)[0] for at in range(0, len(data) - 3, 4))
        return {self.names[one] for one in found if one in self.names}


def other_places(mine, yours, real, test):
    """Where two files of one length differ, without the numbers that mean the same resource in both."""
    out, at, step = [], 0, 4096
    while at < len(mine):
        if mine[at : at + step] == yours[at : at + step]:
            at += step
            continue
        end = min(at + step, len(mine))
        while at < end:
            if mine[at] != yours[at]:
                for start in range(max(at - 2, 0), at + 1):
                    one, other = (int.from_bytes(data[start : start + 4], "little") for data in (mine, yours))
                    if one in real.names and real.names[one] == test.names.get(other):
                        at = start + 3
                        break
                else:
                    out.append(at)
            at += 1
    return out


def what_differs(mine, yours, real=None, test=None):
    """None when both are the same, with two tables: but for the numbers of the resources. Else the words that only one has."""
    if mine == yours:
        return None
    places = other_places(mine, yours, real, test) if real and len(mine) == len(yours) else None
    if places == []:
        return None
    words = [Counter(one.decode() for one in WORD.findall(data)) for data in (mine, yours)]
    told = []
    for who, left in (("the real app", words[0] - words[1]), ("the TEST app", words[1] - words[0])):
        if left:
            more = f" and {len(left) - 20} more" if len(left) > 20 else ""
            told.append(f"only in {who}: {', '.join(repr(one[:120]) for one in sorted(left)[:20])}{more}")
    size = f"{len(places)} bytes differ, the first at {places[0]}" if places else f"{len(mine)} and {len(yours)} bytes"
    return "; ".join([size, *told])


def words_in(data, known):
    """The words in these bytes that are not known, also those with zero bytes between their letters, as in UTF-16."""
    for one in sorted(known, key=len, reverse=True):
        data = data.replace(one.encode(), b"\1")
    return {one.decode() for one in WORD.findall(data) + WORD.findall(data.replace(b"\0", b""))}


def not_from(source, data):
    """None when this binary XML file holds the elements and only the words of its source, and nothing stands behind it."""
    text = re.sub(r"<!--.*?-->|<\?.*?\?>", "", source.read_text(encoding="utf-8"), flags=re.DOTALL)
    elements = re.findall(r"<([\w-]+)", text)
    words = {*elements, *re.findall(r"([\w-]+)=", text), *re.findall(r'"([^"]*)"', text)}
    try:
        if struct.unpack_from("<I", data, 4)[0] != len(data):
            return "something stands behind it, or it is no drawing"
        pieces = list(chunks_in(data, struct.unpack_from("<H", data, 2)[0], len(data), source.name))
        found = [name for name, _ in elements_in(data)]
        more = {text for kind, _, piece in pieces if kind == STRINGS for text in strings_of(piece)} - words
    except (ValueError, IndexError, struct.error):
        return "it is no drawing"
    places = (
        36,
        36 + 4 * struct.unpack_from("<I", data, 16)[0],
    )  # where each word starts: small numbers, which look like one
    more |= words_in(data[: places[0]] + data[places[1] :], words)
    if more:
        return f"it also holds {', '.join(repr(one[:120]) for one in sorted(more)[:20])}"
    if found != elements or {kind for kind, _, _ in pieces} - PARTS_OF_XML:
        return f"it is made of {found}"
    return None


def without_sums(files, hints):
    """A file of hints, opened, with zeros in the place of the sums of the .dex files of its own app: the sum that the packed
    file gives (CRC-32) or the one at the start of the .dex file. Also whether one of them was there."""
    text = hints
    for at in range(8, 25):
        try:
            opened = zlib.decompressobj()
            inside = opened.decompress(hints[at:])
            if opened.eof:  # the eight bytes before it are its two lengths; what stands behind it counts too
                text = hints[: at - 8] + inside + opened.unused_data
                break
        except zlib.error:
            continue
    clean = text
    for one in (files[name] for name in files if DEX.fullmatch(name)):
        for its_sum in (struct.pack("<I", zlib.crc32(one)), one[8:12]):
            clean = clean.replace(its_sum, bytes(4))
    return clean, clean != text


def manifest_differences(real, test, mine, yours):
    """(what is refused, what is other and allowed) of the two manifests."""
    bad, allowed = [], set()
    if len(mine) != len(yours) or [one for one, _ in mine] != [one for one, _ in yours]:
        return ["AndroidManifest.xml has other parts in the TEST app"], allowed
    for (element, left), (_, right) in zip(mine, yours, strict=True):
        for key in left.keys() | right.keys():
            one, other = left.get(key), right.get(key)
            if real.names.get(one, one) == test.names.get(other, other):
                continue
            what = None
            if isinstance(one, str) and isinstance(other, str):
                owned = key == "package" or key == AUTHORITIES or (key == NAME and one == REAL_ID + OWN_PERMISSION)
                if owned and other == one.replace(REAL_ID, TEST_ID):
                    what = "its id"
                elif element == "application" and key == LABEL:
                    what = "its name"  # app_problems looks at the name itself
                elif element == "manifest" and key == VERSION and other == one + "-test":
                    what = "the end of its version"
            if what:
                allowed.add(what)
            else:
                word = f"{key:#x}" if isinstance(key, int) else key
                bad.append(f"AndroidManifest.xml, {element} {left.get(NAME, '')}: {word} is {one!r} and {other!r}")
        for who, own, given in (("the real app", REAL_ID, left), ("the TEST app", TEST_ID, right)):
            names = str(given.get(AUTHORITIES, "")).split(";")
            if any(one.startswith(REAL_ID) and not one.startswith(f"{own}.") for one in names):
                bad.append(f"AndroidManifest.xml, {element}: {who} offers {names} under a foreign id")
    return bad, allowed


def resource_differences(real, test, mine, yours):
    """The same for the two resource tables and their files; also the files that a table names."""
    bad, allowed, named = [], set(), (set(), set())
    if (real.packages, test.packages) not in (([REAL_ID], [TEST_ID]), ([REAL_ID], [REAL_ID])):
        bad.append(f"resources.arsc belongs to {real.packages} and {test.packages}")
    unused, marks = False, []
    for key in sorted(real.values.keys() | test.values.keys(), key=repr):
        name, device = key
        values = [table.by_name(table.values.get(key)) for table in (real, test)]
        contents = [None, None]
        for n, files in enumerate((mine, yours)):
            path = values[n][1][1] if device != "flags" and values[n] and values[n][1][0] == "text" else None
            if path in files:
                named[n].add(path)
                contents[n], values[n] = files[path], (values[n][0], "a file")
        if name == MARK:
            if values[0] is not None:
                bad.append(f"resources.arsc: the real app has {MARK}")
            elif device != "flags":
                marks.append(contents[1])
            continue
        if name == ONE_COLOUR and device != "flags" and (contents[1] is None or len(contents[1]) < EMPTY):
            unused = True  # nothing uses it in the TEST app
            if values[0] is None:
                bad.append(f"{name} has more files than in the real app")
            elif words := words_in(contents[1] or b"", PARTS_OF_PICTURE):
                bad.append(f"the file of {name} that nothing uses holds words: {min(words)!r}")
            continue
        if name == ONE_COLOUR and device == "flags" and values[1] is None:
            continue
        if name == ICON and None not in contents and contents[0][:2] == contents[1][:2] == b"\x03\0":
            parts = real.named_in(contents[0]), test.named_in(contents[1])
            if parts == (SIGN | {ONE_COLOUR}, SIGN | {MARK}):
                allowed.add("the mark on its icon")
            else:
                bad.append(f"the icon is made of {sorted(parts[0])} and {sorted(parts[1])}")
            for (who, source), content in zip(ICON_SOURCES, contents, strict=True):
                if said := not_from(source, content):
                    bad.append(f"the icon of the {who} is not its source: {said}")
            continue
        if values[0] != values[1]:
            bad.append(f"resources.arsc: {name} is {values[0]!r} and {values[1]!r}")
        elif contents[0] is not None and (other := what_differs(*contents, real, test)):
            bad.append(f"the file of {name}: {other}")
    texts = [set(table.texts) - files.keys() for table, files in ((real, mine), (test, yours))]
    for who, left in (("the real app", texts[0] - texts[1]), ("the TEST app", texts[1] - texts[0])):
        bad += [f"resources.arsc: only {who} has the text {one[:120]!r}" for one in sorted(left)]
    if len(marks) > 1:
        bad.append(f"the mark on the icon has {len(marks)} files")
    for content in marks:
        if said := not_from(MARK_SOURCE, content or b""):
            bad.append(f"the mark on the icon is not its source: {said}")
    if unused:
        allowed.add("no one-colour form of its icon")
    return bad, allowed, named


def read(app):
    """{name: content} of each file, and the names that stand there twice."""
    with zipfile.ZipFile(app) as files:
        names = files.namelist()
        return {one: files.read(one) for one in names}, sorted(one for one, n in Counter(names).items() if n > 1)


def packed(data):
    with zipfile.ZipFile(io.BytesIO(data)) as files:
        return [(one.filename, one.CRC, one.file_size) for one in files.infolist()]


def differences(real_app, test_app):
    """([each difference that is refused], [what is other in the TEST app and allowed], the number of files compared)."""
    (mine, twice), (yours, again) = read(real_app), read(test_app)
    bad = [f"{one} stands twice in one app" for one in twice + again]
    real, test = (Table(files.pop("resources.arsc", b"")) for files in (mine, yours))
    manifests = [files.pop("AndroidManifest.xml") for files in (mine, yours)]
    parts = [elements_in(one) for one in manifests]
    if shape_of(manifests[0]) != shape_of(manifests[1]):
        bad.append("AndroidManifest.xml: the parts stand in one another in another way")
    found, allowed = manifest_differences(real, test, *parts)
    bad += found
    found, more, named = resource_differences(real, test, mine, yours)
    bad, allowed = bad + found, allowed | more
    left = sorted((mine.keys() - named[0]) | (yours.keys() - named[1]))
    for name in left:
        one, other = mine.get(name), yours.get(name)
        if HINTS.fullmatch(name) and name.endswith(".prof"):  # the other kind, .profm, needs no sum
            bad += [
                f"{name} of {who} holds no sum of its own .dex files"
                for who, files in (("the real app", mine), ("the TEST app", yours))
                if name in files and not without_sums(files, files[name])[1]
            ]
        if one == other:
            continue
        if one is None or other is None:
            bad.append(f"{name} is only in {'the TEST app' if one is None else 'the real app'}")
        elif name.endswith(".zip"):
            if packed(one) != packed(other):
                bad.append(f"{name} is not the same in the real app and the TEST app")
            else:
                allowed.add("the time in a packed folder")
        else:
            tables, what = (), "numbers of the same resources"
            if DEX.fullmatch(name):  # its start holds the sums of the rest
                one, other, tables = one[:8] + one[32:], other[:8] + other[32:], (real, test)
            elif HINTS.fullmatch(name):
                one, other = without_sums(mine, one)[0], without_sums(yours, other)[0]
                what = "the sums of the Java code"
            if said := what_differs(one, other, *tables):
                bad.append(f"{name} is not the same in the real app and the TEST app: {said}")
            else:
                allowed.add(what)
    return bad, sorted(allowed), len(mine.keys() | yours.keys()) + 2
