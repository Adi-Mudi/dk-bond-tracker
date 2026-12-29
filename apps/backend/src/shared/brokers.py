ONE_BROKER = {"zerodha", "kite", "zerodhakite"}


def clean_broker(name: str | None) -> str | None:
    return "".join(" " if letter.isspace() else letter for letter in name or "").strip() or None


def broker_key(name: str | None) -> str:
    key = "".join(letter.lower() if letter.isascii() else letter for letter in name or "").strip(" ")
    return "zerodha-kite" if key.replace(" ", "").replace("-", "") in ONE_BROKER else key
