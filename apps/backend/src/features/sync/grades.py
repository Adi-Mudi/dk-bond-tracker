"""The one reader of a grade, for every website and for the texts of the old app (FEAT-237 §11)."""

import re

from backend.src.shared.texts import text

LINKED = re.compile(r"PP[-\s]?MLD")  # the kind of the bond (market linked), not a part of the grade
DASHES = re.compile("[\xad\u2010-\u2015\u2212\ufe63\uff0d]")
END = r"(?=$|[\s/(),;:.\]|&\"'\u2019\u201d])"
OLD_MARK = re.compile(rf"(?<=[A-D+-])r{END}")  # "AAAr": an old mark of a market linked bond
AGENCY_WORDS = r"(?:CRISIL|ICRA|\[ICRA\]|CARE|ACUIT[EÉ]|INDIA RATINGS|IND-RA|IND|BWR|IVR|SMERA|FITCH)"
BEFORE_WORD = r"(?:PROVISIONAL|LONG[\s-]?TERM|RATINGS?|RATED)[\s:]*"
BEFORE = rf"[\s:]*(?:{BEFORE_WORD})*"
LETTERS = r"(?:AAA|AA|A|BBB|BB|B|CCC|CC|C|D)"
PLAIN = rf"({LETTERS})(?![A-Z0-9])"
FREE = rf"(?:\[ICRA\]|(?<![A-Z]){AGENCY_WORDS}(?![A-Z])){BEFORE}"
# what follows a letter that is a rating without an agency word
ALONE = r"\s*(?:$|[+\-/(),;|&]|(?:STABLE|POSITIVE|NEGATIVE|DEVELOPING)\b)"
FIRST_GRADE = re.compile(rf"{BEFORE}(?:{AGENCY_WORDS}{BEFORE})?{PLAIN}")
FREE_GRADE = re.compile(FREE + PLAIN)
LATER_GRADE = re.compile(
    rf"(?:[/,;|&](?:{BEFORE}{AGENCY_WORDS}{BEFORE}|[\s:]*(?:{BEFORE_WORD})+|\s*(?={LETTERS}{ALONE}))|{FREE}){PLAIN}"
)
SIGN = re.compile(r"(\s*)([+-])")
# behind a blank and a sign: a plus has no second meaning there, a minus can be a dash before a word or a bracket
SURE_SIGN = {
    "+": re.compile(r"\s*(?:$|[()\]/,]|(?:STABLE|POSITIVE|NEGATIVE|DEVELOPING|WATCH)\b)"),
    "-": re.compile(r"\s*(?:$|[/,])"),
}
CLEAR = re.compile(rf"(?!\s+[1-4]\+?(?![A-Z0-9])){END}")  # "A 1+" is a short-term rating or a broken one
SPECIAL = re.compile(r"\s*(\((?:CE|SO)\))([A-Z0-9]?)")
GRADES = ("AAA", "AA", "A", "BBB", "BB", "B", "CCC", "CC", "C", "D")
KNOWN_GRADE = re.compile(r"(?:AAA|(?:AA|A|BBB|BB|B|CCC|CC|C)[+-]?|D)(?:\((?:CE|SO)\))?")
LOW_GRADE = re.compile(r"BB?(?!B)|C|D")


def low_grade(letters: str | None) -> bool:
    return LOW_GRADE.match(letters or "") is not None


def weakness(letters: str | None) -> tuple[int, int]:
    step = re.match(r"([A-D]+)([+-]?)", letters or "")
    return (GRADES.index(step[1]), ("+", "", "-").index(step[2])) if step else (0, 0)


def ending_order(letters: str | None) -> int:
    """Of two equal grades the one with "(CE)" shows before the one with "(SO)", and that one before the plain one."""
    return 0 if "(CE)" in (letters or "") else 1 if "(SO)" in (letters or "") else 2


def letters(value: object) -> str | None:
    """The grade in a text, also in the text of a rating that ended; only one of the 26 grades.

    The first rating counts, or the lowest later one of BB+ or lower when it is lower (FEAT-237 §11)."""
    found = LINKED.sub(" ", OLD_MARK.sub("", DASHES.sub("-", text(value) or "")).upper()).strip()
    place = FIRST_GRADE.match(found) or FREE_GRADE.search(found)
    if place is None:
        return None
    first = grade_at(found, place)
    later = [grade_at(found, one) for one in LATER_GRADE.finditer(found, place.end())]
    lower = [one for one in later if low_grade(one) and weakness(one) > weakness(first)]
    return max(lower, key=weakness) if lower else first


def grade_at(found: str, place: re.Match[str]) -> str | None:
    """The grade whose letters stand at `place`. In a doubt the lowest reading, when all are BB+ or lower."""
    plain, rest = place[1], found[place.end() :]
    if again := re.match(rf"\s+({plain[0]}+)(?![A-Z0-9])", rest):
        second, _, rest = signed(again[1], rest[again.end() :], alone=False)
        readings, sure = [plain, *second, *(plain + one for one in second)], False
    else:
        readings, sure, rest = signed(plain, rest)
    special = SPECIAL.match(rest)
    known = [one for one in readings if KNOWN_GRADE.fullmatch(one)]
    if not sure or (special and special[2]):
        known = [max(known, key=weakness)] if all(map(low_grade, known)) else []
    return known[0] + (special[1] if special else "") if known else None


def signed(plain: str, rest: str, *, alone: bool = True) -> tuple[list[str], bool, str]:
    """The readings of the letters with the sign behind them, whether that is sure, and what follows."""
    sign = SIGN.match(rest)
    if sign is None:
        return [plain], CLEAR.match(rest) is not None, rest
    after, whole = rest[sign.end() :], plain + sign[2]
    if alone and sign[1] and KNOWN_GRADE.fullmatch(whole) and SURE_SIGN[sign[2]].match(after):
        return [whole], True, after
    if sign[1] or not re.match(END, after):
        return [plain, whole], False, after
    if not KNOWN_GRADE.fullmatch(whole):
        return [plain], False, after
    return [whole], CLEAR.match(after) is not None, after
