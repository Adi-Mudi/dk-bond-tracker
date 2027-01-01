"""One page opened 100 times, for the rule "within 1 second in 95 of 100 openings" (XC-4 of Portfolio and Goals).

The openings only read, so the processors of this computer share them. They work at the same moment and disturb each
other: a measured time gets longer by it, never shorter."""

import multiprocessing
import os
import time
import traceback

OPENINGS = 100
AT_ONCE = min(2, os.process_cpu_count() or 1)  # 4 made an opening on GitHub nearly twice as slow: too near the limit


def timed(open_page, check, runs):
    took = []
    for _ in range(runs):
        began = time.perf_counter()
        answer = open_page()
        took.append(time.perf_counter() - began)
        check(answer)
    return took


def told(way, *work):
    """In a copy of the test process: the times, or the text of what went wrong."""
    try:
        way.send((timed(*work), None))
    except BaseException:  # noqa: BLE001 - the test shows it
        way.send(([], traceback.format_exc()))


def openings(open_page, check):
    """The seconds of every opening, the fastest first; each answer is checked. The first one runs here, where its lines
    are counted as tested."""
    took, copies = timed(open_page, check, 1), []
    fork = multiprocessing.get_context("fork")
    for number in range(AT_ONCE):
        ours, theirs = fork.Pipe(duplex=False)
        runs = len(range(number, OPENINGS - 1, AT_ONCE))
        one = fork.Process(target=told, args=(theirs, open_page, check, runs), daemon=True)
        one.start()
        theirs.close()
        copies.append((one, ours))
    for one, ours in copies:
        times, wrong = ours.recv()
        one.join()
        assert wrong is None, wrong
        took += times
    assert len(took) == OPENINGS
    return sorted(took)
