"""The grade in the text of a website: 26 known grades, nothing joined and nothing guessed (FEAT-237 §11)."""

import itertools
import json
import random
import re

import pytest
from backend.src.features.sync.grades import GRADES, KNOWN_GRADE, letters
from backend.src.features.sync.rules import grade
from backend.src.shared.texts import raw_name
from sources import SAMPLES


@pytest.mark.parametrize(
    ("written", "want"),
    [
        ("CARE A-PP MLD Stable", "A-"),
        ("CARE BBB-PP-MLD", "BBB-"),
        ("Crisil PPMLD AAA/Stable", "AAA"),
        ("CARE PP-MLD A-", "A-"),
        ("IND AAA/Stable", "AAA"),
        ("IND AAA/Stable/IND A1+", "AAA"),
        ("CARE AAA; Stable / CARE A1+", "AAA"),
        ("IND AA A1+", "AA"),
        ("CARE AA A1+; Stable", "AA"),
        ("CARE AA, CARE A", "AA"),
        ("[ICRA]A (Stable), [ICRA]A1", "A"),
        ("CARE A PP LIMITED", "A"),
        ("BB+ (CE)", "BB+(CE)"),
    ],
)
def test_FEAT237_AC5_TC89_a_grade_is_read_as_it_is_meant(written, want):
    assert (grade(written), letters(written)) == (want, want)
    assert KNOWN_GRADE.fullmatch(want)


@pytest.mark.parametrize(
    "written",
    [
        "IND AA A/Stable",
        "IND A AA/Stable",
        "BWR BB B(CE)/Stable",
        "[ICRA]AA A (Stable)",
        "IND AA - Stable",
        "IND AA - (Stable)",
        "CARE A + 1",
        "IND AA A-/Stable",
        "IND A 1+",
        "IND A1+",
        "nAAA",
        "AAA-",
        "AAPL",
        "ICRA APPROVED",
        "Unrated",
        None,
    ],
)
def test_FEAT237_AC5_TC89_a_broken_or_unknown_grade_is_not_guessed(written):
    assert (grade(written), letters(written)) == (None, None)


@pytest.mark.parametrize(
    ("written", "want"),
    [
        ("BB - Stable", "BB-"),
        ("CARE BB -/Stable", "BB-"),
        ("BWR BB + (Stable)", "BB+"),
        ("CARE B - ; Negative", "B-"),
        ("CRISIL CCC - Negative", "CCC-"),
        ("CARE D - Stable", "D"),
        ("CARE D + Stable", "D"),
        ("D+", "D"),
        ("CARE C C", "C"),
        ("CARE BBB - Stable", None),
        ("CARE BBB + Stable", "BBB+"),
        ("CARE BB B", None),
    ],
)
def test_FEAT237_AC5_TC89_of_two_low_readings_the_lower_one_counts(written, want):
    assert (grade(written), letters(written)) == (want, want)


GLUED = "CRISIL Crisil ICRA [ICRA] CARE ACUITE ACUITÉ IND IND-RA BWR IVR SMERA FITCH ind".split()
GLUED += ["India Ratings", "INDIA RATINGS"]


@pytest.mark.parametrize("word", GLUED)
def test_FEAT237_AC5_TC108_an_agency_glued_to_its_grade_is_read(word):
    """NSE sends "CrisilAAA". Every grade behind every agency word, with each text that can follow."""
    plain = [one + sign for one in GRADES for sign in ("", "+", "-") if KNOWN_GRADE.fullmatch(one + sign)]
    assert len(plain) == 26
    for one in plain:
        for tail in ("", "/Stable", " Stable", " (Stable)", "(Stable)", "; Stable", "/A1+", "(CE)", " (SO)/Stable"):
            want = one + ("(CE)" if "(CE)" in tail else "(SO)" if "(SO)" in tail else "")
            assert (one + tail, letters(word + one + tail)) == (one + tail, want)
            assert letters(f"  {word}{one}{tail}") == want


@pytest.mark.parametrize(
    ("written", "want"),
    [
        ("CrisilPPMLDAAA/Stable", "AAA"),
        ("CrisilBB - Stable", "BB-"),
        ("CrisilBB, CARE AA", "BB"),
        ("CrisilD (Withdrawn)", "D"),
        ("CrisilAA A", None),
        ("CrisilAAAA", None),
        ("CrisilA1+", None),
        ("CrisilAAA-", None),
        ("CrisilBBx", None),
        ("CrisilBB1", None),
        ("The CrisilBB", None),
        ("XCRISILBB", None),
        ("CrisilUnrated", None),
        ("BWR AA +", "AA+"),
        ("INDA1+", None),
    ],
)
def test_FEAT237_AC5_TC108_only_at_the_start_and_only_a_whole_grade(written, want):
    assert letters(written) == want


def agency_names():
    """Every name of an agency in the saved answers, and names that begin with an agency word."""
    names = {name for file in sorted(SAMPLES.rglob("*.json")) for name in named(json.loads(file.read_text("utf-8")))}
    assert len(names) >= 14
    return sorted(names | set(OTHER_NAMES))


def named(found, key=""):
    if isinstance(found, dict):
        return {name for one, value in found.items() for name in named(value, one)}
    if isinstance(found, list):
        return {name for value in found for name in named(value, key)}
    return {found} if isinstance(found, str) and re.search(r"agency|NameOfCRA", key, re.IGNORECASE) else set()


OTHER_NAMES = (
    *("CRISIL", "ICRA", "[ICRA]", "CARE", "IND", "IND-RA", "INDIA", "INDIA RATINGS", "CARE RATINGS LIMITED", "CREDIT"),
    *(
        "ICRA LIMITED",
        "Acuite Ratings & Research",
        "Acuité",
        "CAREEDGE",
        "CareEdge Ratings",
        "CRISILRATINGS",
        "ICRAONLINE",
    ),
    *(
        "INDIABULLS",
        "INDCAP",
        "INDBANK",
        "INDUSIND BANK",
        "CAREER",
        "CARD",
        "ICRA ANALYTICS",
        "CARE ADVISORY",
        "FITCH RATINGS",
    ),
)


def test_FEAT237_AC5_TC108_no_name_of_an_agency_or_company_is_a_grade():
    assert [(name, letters(name)) for name in agency_names() if letters(name)] == []


def test_FEAT237_AC5_TC89_only_the_second_reader_gives_the_grade_of_an_end():
    assert (grade("CARE AA (Withdrawn)"), letters("CARE AA (Withdrawn)")) == (None, "AA")
    assert letters("Withdrawn") is None


@pytest.mark.parametrize(
    ("written", "want"),
    [
        ("  Brickwork \xa0 Ratings ", "brickwork ratings"),
        ("X" * 120, "x" * 100),
        ("N.A.", None),
        ("  ", None),
        (None, None),
    ],
)
def test_FEAT237_AC5_TC89_the_raw_name_of_an_agency(written, want):
    assert raw_name(written) == want


KNOWN = [one + sign for one in GRADES for sign in ("+", "", "-") if KNOWN_GRADE.fullmatch(one + sign)]
CLEAR, SIGN, TWO, DOUBT, NOTHING = "clear", "sign", "with and without the sign", "doubt", "nothing"
ENDS = ("/", "(", ")", ",", ";", ":", ".", "]", "|", "&", '"', "'", "\u2019", "\u201d")
DASHES = "\xad\u2010\u2011\u2012\u2013\u2014\u2015\u2212\ufe63\uff0d"
WORDS_AFTER_PLUS = (" Stable", "Stable", " Positive", " Negative", " DEVELOPING", " Watch Developing")
TABLE = (  # what follows the letters, what that means, the sign in it, the grade of "BB" and of "AA" before it
    *((end, CLEAR, "", "BB", "AA") for end in ("", " Stable", " A1+", " 10 years", " 2025-12-26", " (Stable)")),
    *((end + "x", CLEAR, "", "BB", "AA") for end in ENDS),
    *(("r" + end, CLEAR, "", "BB", "AA") for end in ("", " Stable", "/Stable", "(Stable)", ", x")),
    *((mld + "Stable", CLEAR, "", "BB", "AA") for mld in ("PP-MLD", " PP MLD ", "PPMLD", "PP\u2013MLD")),
    *(
        ("-" + end, SIGN, "-", "BB-", "AA-")
        for end in ("", " Stable", " A1+", " 10 years", "r", "r/Stable", "PP-MLDStable")
    ),
    *(("-" + end + "x", SIGN, "-", "BB-", "AA-") for end in ENDS),
    *(
        ("+" + end, SIGN, "+", "BB+", "AA+")
        for end in ("", "/Stable", " Stable", " (Stable)", "; Stable", "r (Stable)")
    ),
    *((dash + "/Stable", SIGN, "-", "BB-", "AA-") for dash in DASHES),
    *(("-" + end, TWO, "-", "BB-", None) for end in ("Stable", "1+", "INC", "A1+", "-", "_", "*")),
    *(("+" + end, TWO, "+", "BB", None) for end in ("Stable", "x", "1", "*")),
    *((" -" + end, SIGN, "-", "BB-", "AA-") for end in ("", "/Stable", " / Stable", ", x")),
    *((" -" + end, TWO, "-", "BB-", None) for end in (" Stable", " (Stable)", "(Stable)", "; x", "Stable", " Watch")),
    *((" +" + end, SIGN, "+", "BB+", "AA+") for end in ("", "/Stable", " (Stable)", "(Stable)", ")", "]", ", x")),
    *((" +" + end, SIGN, "+", "BB+", "AA+") for end in WORDS_AFTER_PLUS),
    *((" +" + end, TWO, "+", "BB", None) for end in (" x", "x", " 2025", "; x", " Stables", " Watchful")),
    *((space + dash + space + "Stable", TWO, "-", "BB-", None) for dash in DASHES for space in ("", " ")),
    *((" " + end, DOUBT, "", "BB", None) for end in ("1", "4+", "1+/Stable", "2 years")),
    *(("- " + end, DOUBT, "-", "BB-", None) for end in ("1", "4+", "1+/Stable")),
    *(("+ " + end, DOUBT, "+", "BB+", None) for end in ("1", "4+")),
    *((end, DOUBT, "", "BB", None) for end in ("_", "*", "_Stable", "* (Stable)", "%")),
    *((end, NOTHING, "", None, None) for end in ("x", "1", "1+", "Stable", "E", "R", "rx", "r1")),
)


def lowest(*readings):
    """The one rule for a doubt."""
    low = KNOWN[KNOWN.index("BB+") :]
    return max(readings, key=KNOWN.index) if all(one in low for one in readings) else None


def meant(plain, kind, sign):
    signed = [plain + sign] if plain + sign in KNOWN else []
    if kind == CLEAR or (kind == SIGN and signed):
        return plain + sign
    if kind == DOUBT:
        return lowest(*signed or [plain])
    return None if kind == NOTHING else lowest(plain, *signed)


@pytest.mark.parametrize(("tail", "kind", "sign", "low", "high"), TABLE)
def test_FEAT237_AC5_TC89_what_follows_the_letters_decides(tail, kind, sign, low, high):
    assert (meant("BB", kind, sign), meant("AA", kind, sign)) == (low, high)
    wrong = []
    for word, space, plain in itertools.product(GLUED, ("", " "), GRADES):
        if (read := letters(word + space + plain + tail)) != meant(plain, kind, sign):
            wrong.append((word + space + plain + tail, read, meant(plain, kind, sign)))
    wrong += [
        (plain + tail, letters(plain + tail)) for plain in GRADES if letters(plain + tail) != meant(plain, kind, sign)
    ]
    assert wrong[:10] == []


SIGNED = (  # what follows a grade with its sign: whether that leaves a doubt
    *(
        (end, False)
        for end in (
            "",
            "/Stable",
            " Stable",
            "(Stable)",
            ", x",
            "; x",
            ":",
            ".",
            "]",
            " - Stable",
            " 10 years",
            " B",
            "r/Stable",
        )
    ),
    *((end, True) for end in ("Stable", "x", "1", "-Stable", "_", "*")),
)


@pytest.mark.parametrize(("tail", "doubt"), SIGNED)
@pytest.mark.parametrize("word", ["", "CARE ", "Crisil", "[ICRA]"])
def test_FEAT237_AC5_TC89_what_follows_the_sign_decides(word, tail, doubt):
    signed = [one for one in KNOWN if one[-1] in "+-"]
    want = [lowest(one[:-1], one) if doubt else one for one in signed]
    assert [letters(word + one + tail) for one in signed] == want


@pytest.mark.parametrize("word", ["", "CARE ", "Crisil", "[ICRA]"])
@pytest.mark.parametrize("special", ["(CE)", "(SO)", " (CE)", " (SO)"])
@pytest.mark.parametrize(
    ("form", "low", "high"),
    [
        ("{0}", "BB", "AA"),
        ("{0}/Stable", "BB", "AA"),
        ("-{0}", "BB-", "AA-"),
        ("+{0} (Stable)", "BB+", "AA+"),
        ("{0}-", "BB", "AA"),
        ("{0}-/Stable", "BB", "AA"),
        ("{0}-Stable", "BB", "AA"),
        ("+{0}-Stable", "BB+", "AA+"),
        ("-{0} - Stable", "BB-", "AA-"),
        ("{0} - Stable", "BB", "AA"),
        (" -{0}", "BB-", None),
        ("{0}Stable", "BB", None),
        ("{0}1", "BB", None),
        ("-{0}Stable", "BB-", None),
        (" - {0}", "BB-", None),
    ],
)
def test_FEAT237_AC5_TC89_the_ending_is_taken_out_and_put_back(word, special, form, low, high):
    end, tail = special.strip(), form.format(special)
    assert letters(f"{word}BB{tail}") == low + end
    assert letters(f"{word}AA{tail}") == (high and high + end)


@pytest.mark.parametrize("word", ["", "CARE ", "Crisil", "[ICRA]"])
@pytest.mark.parametrize(
    ("written", "want"),
    [
        *(
            ("AA A", None),
            ("A A", None),
            ("A AA", None),
            ("BBB B", None),
            ("BB B", None),
            ("BB B-", None),
            ("B BB", None),
        ),
        *(("B B", "B"), ("B B-", "B-"), ("B B-/Stable", "B-"), ("B B - Stable", "B-"), ("B B-Stable", "B-")),
        *(("B B+", "B"), ("C C", "C"), ("CC C", "C"), ("CC C-", "C-"), ("CC C - Stable", "C-"), ("C C-", "C-")),
        *(("C CC", "C"), ("C C - Stable", "C-"), ("D D", "D"), ("D D-", "D"), ("CCC C(CE)", "C(CE)")),
    ],
)
def test_FEAT237_AC5_TC89_the_same_letter_again_keeps_its_sign(word, written, want):
    assert letters(word + written) == want


@pytest.mark.parametrize(
    ("written", "want"),
    [
        ("CrisilBB-Stable", "BB-"),
        ("CRISIL BB\u2013Stable", "BB-"),
        ("CrisilA-1+", None),
        ("CRISIL A-1+", None),
        ("CrisilAA-INC", None),
        ("CrisilAA-SO", None),
        ("CrisilAA+x", None),
        ("CRISIL AA-Stable", None),
        ("CRISIL AAA-Stable", None),
        ("CRISIL AA-r/Stable", "AA-"),
        ("CrisilBBB-A1+", None),
        ("CARE BB+Stable", "BB"),
        ("CRISIL BB(CE)-Stable", "BB(CE)"),
        ("CRISIL BB - (CE)", "BB-(CE)"),
        ("AAA - Stable", None),
        ("CrisilProvisionalD", "D"),
        ("CrisilLongTermBB", "BB"),
        ("Provisional D", "D"),
        ("Long-term D", "D"),
        ("Long Term Rating: BB-", "BB-"),
        ("Rated D", "D"),
        ("Rating: [ICRA]D", "D"),
        ("Provisional CrisilD", "D"),
        ("CRISIL Ratings: BB-", "BB-"),
        ("CRISIL Ratings D", "D"),
        ("India Ratings BB-", "BB-"),
        ("Outlook of India Ratings: BB-/Stable", "BB-"),
        ("CARE Dr", "D"),
        ("CARE DR LAL", None),
        ("CARE A-PP-MLDStable", "A-"),
        ("CARE A-PP-MLD1+", None),
        ("CARE BBPP-MLDB", None),
        ("CARE AAPP-MLDA", None),
        ("CARE BPP-MLDB", "B"),
        ("CRISIL AA- A1+", "AA-"),
        ("CRISIL BB+-", "BB"),
        ("CRISIL BB-+", "BB-"),
        ("Long-term rating: CARE BB", "BB"),
        ("Crisil(CE)AA", None),
        ("CrisilB 1+", "B"),
        ("CrisilD 1", "D"),
        ("CARE AA (downgraded to 4)", "AA"),
        ("IND AA(EXP)/Stable", "AA"),
        ("Cared for by the issuer", "D"),
        ("CARE A1+, CARE AA", "AA"),
        ("CARE BBx, CARE AA", "AA"),
        ("CrisilA1+, CrisilD", None),
        ("A1+/D", None),
    ],
)
def test_FEAT237_AC5_TC108_the_cases_of_the_audits(written, want):
    assert letters(written) == want


@pytest.mark.parametrize(
    ("written", "want"),
    [
        ("Crisil AAA/CARE D", "D"),
        ("CrisilAAA/CARE D", "D"),
        ("CARE BB, CARE D", "D"),
        ("CARE AA, CARE A, CARE D", "D"),
        ("CARE AA, CARE D, CARE BB", "D"),
        ("CARE AA, CARE BB-Stable", "BB-"),
        ("CARE AA, CARE BB - Stable", "BB-"),
        ("CARE AA, CrisilBB-Stable", "BB-"),
        ("CARE AA/CARE C C-", "C-"),
        ("CARE AAA/CARE BB(CE)", "BB(CE)"),
        ("CARE AAA(CE)/CARE BB", "BB"),
        ("CARE AAA/CARE BB*", "BB"),
        ("CARE AA, CARE D+", "D"),
        ("CARE AA - Stable, CARE D", "D"),
        ("CARE AA (upgraded from CARE BB)", "BB"),
        ("CARE AA (upgraded from CARE AA-)", "AA"),
        ("CARE BB (downgraded from CARE BBB)", "BB"),
        ("CARE BB- (downgraded from CARE BB)", "BB-"),
        ("CARE AA, CARE BBB-", "AA"),
        ("CARE AA, CARE BB B", "AA"),
        ("CARE AA - Stable, CARE A", None),
        ("CARE AA, CARE BBx", "AA"),
        ("AA, CrisilD", "D"),
        ("AA/CrisilD", "D"),
        ("AA;CrisilD", "D"),
        ("CARE AA CrisilD", "AA"),
        ("CARE AA (CrisilD)", "AA"),
        ("CARE AA (cared for)", "AA"),
        ("CARE AA cared for", "AA"),
        ("CARE AA (scare D)", "AA"),
        ("BB/D", "D"),
        ("CARE AA, D", "D"),
        ("CARE AA; D/Stable", "D"),
        ("CARE AA; D (Stable)", "D"),
        ("CARE AA, BB, A", "BB"),
        ("CARE AA, BB; A", "BB"),
        ("CARE AA, BB-", "BB-"),
        ("CARE AA, BB - Stable", "BB-"),
        ("CARE AA, BB Stable", "BB"),
        ("CARE AA, BB negative", "BB"),
        ("CARE AA; B Series", "AA"),
        ("CARE AA, D Block", "AA"),
        ("CARE AA (Tranche B)", "AA"),
        ("CARE AA (Series D)", "AA"),
        ("CARE AA/A4", "AA"),
        ("CARE AA, C.E.", "AA"),
        ("CARE AAA / CARE A+ / CARE D", "D"),
        ("CRISIL AA-Stable / D", "D"),
        ("CARE AAA- / D", "D"),
        ("CARE A-1+ / D", "D"),
        ("CRISIL AAA / Provisional D", "D"),
        ("CRISIL AAA; Provisional BB-", "BB-"),
        ("CRISIL AAA; Long-Term D", "D"),
        ("CRISIL AAA; rated D by the agency", "D"),
        ("CRISIL AAA; Rating: BB B", "AAA"),
        ("CRISIL AAA | D", "D"),
        ("CRISIL AAA & D", "D"),
        ("CRISIL AAA|D|A", "D"),
        ("CRISIL AAA & CrisilD", "D"),
        ("CRISIL AAA [ICRA]D", "D"),
        ("CRISIL AAA India Ratings D", "D"),
        ("CARE AA; CARE A (CE)", "AA"),
        ("CRISIL AA+ - D", "AA+"),
        ("CRISIL AAA; Downgraded to BB-", "AAA"),
        ("CARE BB+ / A4+ (ISSUER NOT COOPERATING)", "BB+"),
        ("CARE AAA/CARE BBr/Stable", "BB"),
    ],
)
def test_FEAT237_AC5_TC89_a_low_rating_later_in_the_text_counts(written, want):
    assert letters(written) == want


SPACED = (  # behind a blank and a sign: whether the sign is sure behind a plus, and behind a minus
    *((end, True, True) for end in ("", " ", "/Stable", " / Stable", ",x", " , x")),
    *((end, True, False) for end in ("(Stable)", " (Stable)", ")", "]", *WORDS_AFTER_PLUS)),
    *((end, False, False) for end in (" x", " A1", " [x", " 2 years", ";x", "*", " - Stable")),
)


@pytest.mark.parametrize("special", ["", "(CE)", " (CE)", "(SO)", " (SO)"])
@pytest.mark.parametrize(("tail", "plus", "minus"), SPACED)
@pytest.mark.parametrize("sign", ["+", "-"])
def test_FEAT237_AC5_TC108_a_blank_before_the_sign(sign, tail, plus, minus, special):
    """The ending "(CE)" is a bracket: sure behind a plus, a doubt behind a minus."""
    sure = (sign == "+") if special else (plus if sign == "+" else minus)
    wrong = []
    for word, plain in itertools.product(("", "BWR ", "CARE ", "[ICRA]"), GRADES):
        want = meant(plain, SIGN if sure and plain + sign in KNOWN else TWO, sign)
        if special and re.match("[A-Z0-9]", tail):  # a letter glued behind the ending is a doubt
            want = want if want in KNOWN[KNOWN.index("BB+") :] else None
        want = want and want + special.strip()
        written = f"{word}{plain} {sign}{special}{tail}"
        if (read := letters(written)) != want:
            wrong.append((written, read, want))
    assert wrong == []


def some_rating(pick, places, tails):
    """A rating somewhere in a text: its words, and the letters, the kind and the sign by the table."""
    tail, kind, sign, _, _ = pick.choice(tails)
    plain = pick.choice(GRADES)
    return pick.choice(places) + plain + tail, (plain, kind, sign)


def grades_of(ratings):
    """A sign behind a blank that stood at the end is sure only when the next rating begins behind "/" or ","."""
    for (written, (plain, kind, sign)), (follows, _) in zip(ratings, [*ratings[1:], ("/", None)], strict=True):
        sure = follows.lstrip()[0] in ("/,(" if sign == "+" else "/,")
        yield meant(plain, kind if sure or not written.endswith((" +", " -")) else TWO, sign)


def test_FEAT237_AC5_TC89_no_text_gets_a_better_grade_than_it_says():
    """Up to four ratings in one text: the first counts, or the lowest later one of BB+ or lower."""
    pick, low, wrong, lowered = random.Random(237), KNOWN[KNOWN.index("BB+") :], [], 0  # noqa: S311 - test data
    tails = [row for row in TABLE if row[1] != NOTHING]
    first_place = ["", *(word + space for word in GLUED for space in ("", " "))]
    later_place = [f"{mark}{word} " for mark in ("/", ", ", "; ", " | ", " & ", " ", " (") for word in GLUED]
    later_place += [f"{mark}{word}" for mark in ("/", ", ", ";", "|", "& ") for word in GLUED]
    later_place += [
        f"{mark}{word} " for mark in ("/", ", ", "; ") for word in ("Provisional", "Long-term rating:", "rated")
    ]
    for _ in range(20_000):
        ratings = [some_rating(pick, first_place, tails)]
        ratings += [some_rating(pick, later_place, TABLE) for _ in range(pick.randrange(4))]
        written, (first, *later) = "".join(more for more, _ in ratings), grades_of(ratings)
        under = [one for one in later if one in low and (first is None or KNOWN.index(one) > KNOWN.index(first))]
        want = max(under, key=KNOWN.index) if under else first
        lowered += bool(under)
        if (read := letters(written)) != want:
            wrong.append((written, read, want))
    assert lowered > 5_000
    assert (len(wrong), wrong[:10]) == (0, [])
