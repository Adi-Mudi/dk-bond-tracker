"""Asks the registries of other makers politely; used by check_supply_chain.py and check_origin.py.

At most three questions at once to one registry. When it says "too many" (429) or is out of order (5xx), every question to it
waits as long as it asks for (Retry-After), else 5, 10, 20 and 40 seconds. After three questions without an answer that
registry counts as closed for this run, so a refusal costs minutes and not hours. The caller gets Refused for that one
question and goes on with the others.
"""

import threading
import time
import urllib.error
import urllib.parse
import urllib.request

AT_ONCE, TRIES, LONGEST, CLOSED_AFTER = 3, 5, 60, 3


class Refused(OSError):
    """A registry gave no answer; nothing is known about what was asked."""


class Host:
    def __init__(self):
        self.places, self.until, self.unanswered = threading.Semaphore(AT_ONCE), 0.0, 0


HOSTS, LOCK = {}, threading.Lock()


def pause(problem, attempt):
    """Seconds to wait: what the registry asks for, at most a minute."""
    asked = (getattr(problem, "headers", None) or {}).get("Retry-After") or ""
    return min(int(asked) if asked.isdigit() else 5 * 2**attempt, LONGEST)


def get(address, headers=None, data=None, missing=(404,)):
    """The bytes at an address, or None when there is no such page."""
    name = urllib.parse.urlsplit(address).netloc
    with LOCK:
        host = HOSTS.setdefault(name, Host())
    with host.places:
        for attempt in range(TRIES):
            if host.unanswered >= CLOSED_AFTER:
                raise Refused(f"{name} answers no more questions today")
            time.sleep(max(0.0, host.until - time.monotonic()))
            try:
                asked = urllib.request.Request(address, data=data, headers=headers or {})  # noqa: S310 - fixed https registry addresses
                with urllib.request.urlopen(asked, timeout=60) as answer:  # noqa: S310 - fixed https registry addresses
                    page = answer.read()
                host.unanswered = 0
                return page
            except urllib.error.HTTPError as problem:
                if problem.code in missing:
                    return None
                if problem.code != 429 and problem.code < 500:
                    raise Refused(f"{name} answers {problem.code}") from problem
                why, wait = f"{name} answers {problem.code}", pause(problem, attempt)
            except OSError as problem:
                why, wait = f"{name} cannot be reached ({type(problem).__name__})", pause(problem, attempt)
            host.until = max(host.until, time.monotonic() + wait)
        host.unanswered += 1
    raise Refused(why)
