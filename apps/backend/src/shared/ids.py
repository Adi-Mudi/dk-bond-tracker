import functools
import secrets

CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
PAIRS = [a + b for a in CROCKFORD for b in CROCKFORD]  # 10 bits at a time: the import makes 11,500 ids on a slow phone


@functools.lru_cache(maxsize=8)
def _stamp(now_ms: int) -> str:
    return "".join(CROCKFORD[(now_ms >> shift) & 31] for shift in range(45, -1, -5))


def new_id(now_ms: int) -> str:
    """A ULID: 10 characters of time (48 bits), 16 random ones (80 bits), Crockford base 32, 26 in all."""
    r = int.from_bytes(secrets.token_bytes(10), "big")
    return _stamp(now_ms) + "".join(PAIRS[(r >> shift) & 1023] for shift in range(70, -1, -10))
