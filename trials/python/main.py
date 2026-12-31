import json
import os
import time

started = time.perf_counter()

try:
    import trial

    read = time.perf_counter()
    said = trial.use()
except Exception as fault:
    read = time.perf_counter()
    said = f"fault {type(fault).__name__}: {fault}"
used = time.perf_counter()


def stops():
    """A stop inside the part, as a debugger makes it, and a list of the slowest calls, as a profiler makes it."""
    import bdb
    import cProfile
    import pstats

    class Stop(bdb.Bdb):
        found = None

        def user_line(self, frame):
            self.found = f"{os.path.basename(frame.f_code.co_filename)}:{frame.f_lineno}"
            self.set_quit()

    one = Stop()
    one.runcall(trial.use)
    slow = cProfile.Profile()
    slow.runcall(trial.use)
    return {"debugger_stopped_at": one.found, "profiler_calls": pstats.Stats(slow).total_calls}


more = {}
if os.environ.get("TRIAL_TOOLS"):
    more = stops()
part = os.environ["TRIAL_OUT"] + ".part"
with open(part, "w") as file:
    file.write(json.dumps({"load_ms": round((read - started) * 1000, 1), "use_ms": round((used - read) * 1000, 1), "said": said[:200], **more}))
os.replace(part, os.environ["TRIAL_OUT"])
time.sleep(3600)
