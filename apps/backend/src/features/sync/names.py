import re

from backend.src.shared.texts import text

OTHER_NAMES = re.compile(r"\((?:erstwhile|formerly|previously|earlier)\b.*?\)", re.IGNORECASE)
LEGAL_WORDS = re.compile(r"\b(?:(?:private|pvt)\b\.?\s+)?(?:limited|ltd)\b.*$", re.IGNORECASE)
CUT = str.maketrans(dict.fromkeys(".,-&()/'", " "))
LEGAL = (" LIMITED ", " LTD ", " PRIVATE ", " PVT ")
SMALL = str.maketrans("abcdefghijklmnopqrstuvwxyz", "ABCDEFGHIJKLMNOPQRSTUVWXYZ")


def name_key(name: str | None) -> str:
    """The name as issuer_company.normalised_name writes it, for an own name of a company no website named (DBC-03)."""
    words = f" {(name or '').translate(SMALL).translate(CUT)} "
    for word in LEGAL:
        words = words.replace(word, " ")
    return words.replace(" ", "")


def company_key(value: object) -> str:
    words = OTHER_NAMES.sub(" ", text(value) or "").lower().replace("&", " and ")
    short = {"ltd": "limited", "pvt": "private", "co": "company", "corpn": "corporation"}
    return " ".join(short.get(word, word) for word in re.findall(r"[a-z0-9]+", words) if word != "the")


def spellings(name: str) -> list[str]:
    full = re.sub(
        r"\bPvt\b\.?", "Private", re.sub(r"\bLtd\b\.?", "Limited", name, flags=re.IGNORECASE), flags=re.IGNORECASE
    )
    other = re.sub(r"\sand\s", " & ", full, flags=re.IGNORECASE) if " & " not in full else full.replace(" & ", " and ")
    return list(dict.fromkeys([full, other]))


def without_legal_words(name: str) -> str:
    plain = re.sub(r"\(.*?\)", " ", name)
    return " ".join(LEGAL_WORDS.sub("", plain).split()) or name
