import collections
import contextlib
import datetime as dt
import email.utils
import queue
import re
import secrets
import threading
import time
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from urllib.parse import quote

from backend.src.features.sync.gateways.config import APPROVED_HOSTS, MAX_BYTES, Page, SourceConfig
from backend.src.features.sync.gateways.repeats import Repeats
from backend.src.features.sync.rules import SourceFailed
from backend.src.shared import logging as log
from backend.src.shared import web_client
from backend.src.shared.config import WEBSITES

__all__ = ["DEADLINE_S", "MAX_BYTES", "Answer", "Caller", "Deadline"]

DEADLINE_S: float = WEBSITES[
    "deadline_s"
]  # with the storing and the read after it, it fits into the 30 s of the app (time_plan in design/nfr/nfr-design.json)
ATTEMPTS: int = WEBSITES["attempts"]
REDIRECTS: int = WEBSITES["redirects"]
KEPT_ANSWERS: int = WEBSITES["kept_answers"]
KEPT_BYTES: int = WEBSITES["kept_bytes"]
RETRIED = frozenset({502, 503, 504})
CUT = "line cut"
REFUSED = frozenset({401, 403, 418})
WALL_MARKS = (b"access denied", b"just a moment", b"cf-chl", b"request rejected", b"unauthorised access")
HEADINGS = re.compile(rb"<(?:title|h1|h2)[^>]*>(.*?)</(?:title|h1|h2)", re.DOTALL)
CONTENT = {"json": ("json",), "html": ("html",), "xml": ("xml",), "file": ("",)}


def is_approved(url: web_client.URL) -> bool:
    return url.scheme == "https" and url.host in APPROVED_HOSTS and url.port in (None, 443)


def failure_of(error: web_client.HTTPError) -> SourceFailed:
    if isinstance(error, web_client.TimeoutException) and not isinstance(error, web_client.ConnectTimeout):
        return SourceFailed("timeout", "read")
    if isinstance(error, web_client.DecodingError):
        return SourceFailed("layout_changed", "encoding")
    return SourceFailed("unreachable", CUT if isinstance(error, web_client.LINE_CUT) else type(error).__name__)


@dataclass(frozen=True)
class Answer:
    status: int
    headers: web_client.Headers
    body: bytes
    onward: web_client.Request | None = None


class Deadline:
    def __init__(self, seconds: float | None = None) -> None:
        self._end = time.monotonic() + (DEADLINE_S if seconds is None else seconds)
        self.closed = False
        self._answered: set[str] = set()
        self._from_memory: set[str] = set()

    def note(self, code: str, from_memory: bool = False) -> None:
        (self._from_memory if from_memory else self._answered).add(code)

    def answered(self) -> bool:
        """A website sent something over the line, a refusal too."""
        return bool(self._answered)

    def only_from_memory(self) -> set[str]:
        """The websites that were read from a kept answer alone, which says nothing about the line."""
        return self._from_memory - self._answered

    def left(self) -> float:
        return self._end - time.monotonic()

    def over(self) -> bool:
        """The answer is given or the time is up: no repeat is taken any more, and none is noted in the database."""
        return self.closed or self.left() <= 0

    def need(self) -> float:
        left = self.left()
        if left <= 0:
            raise SourceFailed("timeout", "deadline")
        return left


def retry_seconds(value: str | None, most: int, unknown: int) -> int:
    if value is None:
        return unknown
    if value.strip().isdigit():
        return max(1, min(int(value), most))
    try:
        at = email.utils.parsedate_to_datetime(value)
    except ValueError:
        return unknown
    at = at if at.tzinfo else at.replace(tzinfo=dt.UTC)
    return max(1, min(int((at - dt.datetime.now(dt.UTC)).total_seconds()), most))


def is_wall(body: bytes) -> bool:
    start = body[:20_000].lower()
    if len(body) > 20_000:
        start = b" ".join(HEADINGS.findall(start))
    return any(mark in start for mark in WALL_MARKS)


class Caller:
    def __init__(
        self, transport: web_client.BaseTransport | None = None, repeats: dict[str, Repeats] | None = None
    ) -> None:
        self._http = web_client.open_client(transport)
        self._guard = threading.Lock()
        self._hosts: dict[str, threading.Semaphore] = {}
        self._calls: dict[str, collections.deque[float]] = {}
        self._pauses: dict[str, tuple[float, bool]] = {}
        self._repeats = {} if repeats is None else repeats
        self._kept: dict[str, tuple[float, Answer]] = {}
        self._downloads: dict[str, tuple[threading.Lock, int]] = {}

    def get(self, config: SourceConfig, page: Page, values: Mapping[str, str], deadline: Deadline) -> Answer:
        self._check_pause(config)
        path = page.path.format_map({k: quote(v, safe="/" if k.endswith("_path") else "") for k, v in values.items()})
        query = {k: v.format_map(values) for k, v in page.query.items()}
        request = self._http.build_request(page.base_url + path, query or None, config.headers)
        if not page.keep_minutes:
            return self._try(config, page, request, deadline)
        address = str(request.url)
        with self._one_download(address, deadline):
            answer = self._kept_answer(address)
            if answer is None:
                answer = self._try(config, page, request, deadline)
                self._keep(address, page, answer)
            else:
                deadline.note(config.code, from_memory=True)
            return answer

    @contextlib.contextmanager
    def _one_download(self, address: str, deadline: Deadline) -> Iterator[None]:
        with self._guard:
            turn, users = self._downloads.get(address, (threading.Lock(), 0))
            self._downloads[address] = (turn, users + 1)
        try:
            if not turn.acquire(timeout=deadline.need()):
                raise SourceFailed("timeout", "deadline")
            try:
                yield
            finally:
                turn.release()
        finally:
            with self._guard:
                turn, users = self._downloads.pop(address)
                if users > 1:
                    self._downloads[address] = (turn, users - 1)

    def _keep(self, address: str, page: Page, answer: Answer) -> None:
        if answer.status != 200:
            return
        with self._guard:
            self._kept[address] = (time.monotonic() + page.keep_minutes * 60, answer)
            while len(self._kept) > KEPT_ANSWERS or sum(len(one.body) for _, one in self._kept.values()) > KEPT_BYTES:
                del self._kept[min(self._kept, key=lambda name: self._kept[name][0])]

    def _kept_answer(self, address: str) -> Answer | None:
        with self._guard:
            now = time.monotonic()
            self._kept = {name: row for name, row in self._kept.items() if row[0] > now}
            row = self._kept.get(address)
        return row[1] if row else None

    def _try(self, config: SourceConfig, page: Page, request: web_client.Request, deadline: Deadline) -> Answer:
        waits = 0
        repeats = self._repeats_of(config)
        for attempt in range(1, ATTEMPTS + 1):
            try:
                answer = self._follow(config, page, request, deadline, attempt)
            except SourceFailed as failure:
                if config.cut_pause_minutes and failure.field == CUT:
                    self._pause(config, config.cut_pause_minutes * 60, refused=False)
                    log.event("source_blocked", source=config.code, reason=CUT)
                    raise
                if failure.kind not in ("timeout", "unreachable") or attempt == ATTEMPTS or deadline.over():
                    raise
                if not repeats.take():
                    raise
                self._pause_before_retry(config, attempt, deadline)
                continue
            if answer.status == 429:
                waits += 1
                self._wait_as_told(config, answer, waits, repeats, deadline)
            elif answer.status in RETRIED and attempt < ATTEMPTS and not deadline.over() and repeats.take():
                self._pause_before_retry(config, attempt, deadline)
            else:
                return self._judge(config, page, answer)
        raise SourceFailed("rate_limited", retry_after=config.waits.unknown)

    def _repeats_of(self, config: SourceConfig) -> Repeats:
        with self._guard:
            return self._repeats.setdefault(config.code, Repeats())

    def _check_pause(self, config: SourceConfig) -> None:
        with self._guard:
            until, refused = self._pauses.get(config.code, (0.0, False))
        left = until - time.monotonic()
        if left > 0:
            log.event("source_blocked", source=config.code, reason="left alone, not asked")
            raise SourceFailed("blocked" if refused else "rate_limited", retry_after=max(1, round(left)))

    def _pause(self, config: SourceConfig, seconds: float, refused: bool) -> None:
        with self._guard:
            self._pauses[config.code] = (time.monotonic() + seconds, refused)

    def _pause_before_retry(self, config: SourceConfig, attempt: int, deadline: Deadline) -> None:
        self._check_wanted(deadline)
        longest = config.waits.retry * min(2, 2 ** (attempt - 1))
        wait = secrets.SystemRandom().uniform(longest / 2, longest)
        time.sleep(min(wait, deadline.need()))

    def _wait_as_told(
        self, config: SourceConfig, answer: Answer, waits: int, repeats: Repeats, deadline: Deadline
    ) -> None:
        if waits == ATTEMPTS:
            self.block(config, "third 429")
        wait = retry_seconds(answer.headers.get("Retry-After"), config.waits.blocked, config.waits.unknown)
        if deadline.closed or wait >= deadline.left() or not repeats.take():
            self._pause(config, wait, refused=False)
            raise SourceFailed("rate_limited", retry_after=wait)
        time.sleep(wait)

    def block(self, config: SourceConfig, reason: str) -> None:
        self._pause(config, config.waits.blocked, refused=True)
        log.event("source_blocked", source=config.code, reason=reason)
        raise SourceFailed("blocked", reason)

    def _judge(self, config: SourceConfig, page: Page, answer: Answer) -> Answer:
        if self._is_not_found(config, answer):
            return answer
        if answer.status in REFUSED:
            self.block(config, f"status {answer.status}")
        if 300 <= answer.status < 500:
            raise SourceFailed("layout_changed", f"status {answer.status}")
        if answer.status >= 500:
            raise SourceFailed("server_error", f"status {answer.status}")
        kind = answer.headers.get("Content-Type", "").lower()
        if not any(word in kind for word in CONTENT[page.kind]):
            if is_wall(answer.body):
                self.block(config, "block page")
            raise SourceFailed("layout_changed", "content type")
        if page.kind == "file" and answer.body.lstrip()[:1] == b"<":
            if is_wall(answer.body):
                self.block(config, "block page")
            raise SourceFailed("layout_changed", "content type")
        is_data = page.kind == "json" and answer.body.lstrip()[:1] in (b"{", b"[")
        if page.kind in ("html", "json") and not is_data and is_wall(answer.body):
            self.block(config, "block page")
        return answer

    def _follow(
        self, config: SourceConfig, page: Page, request: web_client.Request, deadline: Deadline, attempt: int
    ) -> Answer:
        for hop in range(REDIRECTS + 1):
            self._check_address(config, request.url)
            self._take_turn(config, deadline)
            answer = self._call(config, page, request, deadline, (attempt, hop))
            if answer.onward is None:
                return answer
            if answer.onward.url.host != request.url.host:
                answer.onward.headers.pop("Referer", None)
            request = answer.onward
        raise SourceFailed("layout_changed", "redirects")

    def _check_address(self, config: SourceConfig, url: web_client.URL) -> None:
        if not is_approved(url):
            log.event("source_blocked", source=config.code, reason="address not approved")
            raise SourceFailed("config_error", "address not approved")

    def _check_wanted(self, deadline: Deadline) -> None:
        """A Fetch that is over needs no more questions; also one that waited for its turn is not sent."""
        if deadline.closed:
            raise SourceFailed("timeout", "answer already given")

    def _take_turn(self, config: SourceConfig, deadline: Deadline) -> None:
        deadline.need()
        self._check_wanted(deadline)
        with self._guard:
            calls = self._calls.setdefault(config.code, collections.deque())
            now = time.monotonic()
            while calls and now - calls[0] >= 60:
                calls.popleft()
            full = len(calls) >= config.requests_per_minute
            wait = max(0.0, calls[-config.requests_per_minute] + 60 - now) if full else 0.0
            if wait < deadline.left():
                calls.append(now + wait)
        if wait >= deadline.left():
            raise SourceFailed("rate_limited", retry_after=max(1, min(60, round(wait))))
        time.sleep(wait)

    def _call(
        self, config: SourceConfig, page: Page, request: web_client.Request, deadline: Deadline, step: tuple[int, int]
    ) -> Answer:
        attempt, hop = step  # which try, and which address of it
        host = request.url.host
        with self._guard:
            turn = self._hosts.setdefault(host, threading.Semaphore(config.parallel))
        if not turn.acquire(timeout=deadline.need()):
            raise SourceFailed("timeout", "deadline")
        try:
            self._check_wanted(deadline)
            self._check_pause(config)
        except SourceFailed:
            turn.release()
            raise
        if attempt == 1 and hop == 0:
            self._repeats_of(config).earn()
        elif attempt > 1 and hop > 0:
            self._repeats_of(config).pay()
        started, status = time.monotonic(), None
        try:
            answer = self._in_time(lambda: self._send_and_note(config, request, page, deadline), deadline, turn)
            status = answer.status
            deadline.note(config.code)
            return answer
        finally:
            log.event(
                "outbound_call",
                failed=status is None or (status >= 400 and status != config.not_found_status),
                source=config.code,
                host=host,
                pathTemplate=page.path.replace("{isin}", "{id}"),
                status=status,
                durationMs=round((time.monotonic() - started) * 1000),
                attempt=attempt,
                breaker="closed",
            )

    def _in_time(self, work: Callable[[], Answer], deadline: Deadline, turn: threading.Semaphore) -> Answer:
        box: queue.Queue[Answer | web_client.HTTPError | SourceFailed] = queue.Queue(1)

        def run() -> None:
            result: Answer | web_client.HTTPError | SourceFailed = SourceFailed("unreachable", "call")
            try:
                result = work()
            except (web_client.HTTPError, SourceFailed) as error:
                result = error
            except (
                OSError,
                RuntimeError,
                ValueError,
                LookupError,
                TypeError,
                AttributeError,
                web_client.InvalidURL,
            ) as error:
                result = SourceFailed("unreachable", type(error).__name__)
            finally:
                turn.release()
                box.put(result)

        try:
            threading.Thread(target=run, daemon=True, name="source-call").start()
        except RuntimeError as error:
            turn.release()
            raise SourceFailed("unreachable", "no free thread") from error
        try:
            result = box.get(timeout=deadline.need())
        except queue.Empty:
            raise SourceFailed("timeout", "deadline") from None
        if isinstance(result, web_client.HTTPError):
            raise failure_of(result)
        if isinstance(result, SourceFailed):
            raise result
        return result

    def _is_not_found(self, config: SourceConfig, answer: Answer) -> bool:
        return answer.status == config.not_found_status and config.not_found_text.encode() in answer.body

    def _send_and_note(
        self, config: SourceConfig, request: web_client.Request, page: Page, deadline: Deadline
    ) -> Answer:
        answer = self._send(config, request, page, deadline)
        if answer.status in REFUSED and not self._is_not_found(config, answer):
            self._pause(config, config.waits.blocked, refused=True)
        return answer

    def _send(self, config: SourceConfig, request: web_client.Request, page: Page, deadline: Deadline) -> Answer:
        left = max(0.1, deadline.left())
        limits = web_client.Timeout(read=min(page.read_timeout_s, left), connect=min(config.waits.connect, left))
        response = self._http.send(request, limits)
        try:
            body = bytearray()
            for chunk in response.iter_bytes():
                deadline.need()
                body += chunk
                if len(body) > page.max_bytes:
                    raise SourceFailed("layout_changed", "size")
            return Answer(response.status_code, response.headers, bytes(body), response.next_request)
        finally:
            response.close()
