"""Compiles the engine for the app: compile_engine.py <folder of this build>

Only the compiled files stay, and main.py: the app reads its start file as text and cannot start a compiled one.

Without it the phone compiles every file again at each start (NFR-PERF-004). The folder is made new by every build, and
no source file stays beside a compiled one, so old code can never run. The names inside are those of the folder and
the files hold a mark of the source in place of a time, so two builds of one commit are the same."""

import py_compile
import sys
from pathlib import Path


def compile_engine(folder):
    """The number of compiled files. Every fault ends the build."""
    old = [one.relative_to(folder) for one in folder.rglob("*.pyc")]
    if old:
        raise SystemExit(f"compiled files are there before the compiling: {old[:3]}")
    sources = sorted(folder.rglob("*.py"))
    start = folder / "main.py"
    if start not in sources:
        raise SystemExit(f"no main.py in {folder}")
    sources.remove(start)
    for source in sources:
        name = source.relative_to(folder).as_posix()
        mode = py_compile.PycInvalidationMode.CHECKED_HASH
        try:
            py_compile.compile(source, source.with_suffix(".pyc"), name, doraise=True, invalidation_mode=mode)
        except py_compile.PyCompileError as fault:
            raise SystemExit(f"{name} cannot be compiled: {fault}") from None
    for source in sources:
        source.unlink()
    return len(sources)


if __name__ == "__main__":
    print(f"engine compiled: {compile_engine(Path(sys.argv[1]).resolve())} files, Python {sys.version.split()[0]}")
