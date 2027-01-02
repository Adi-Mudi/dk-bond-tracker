"""same_tree.py <commit that built the files> [final commit, HEAD]: is the final tree the one that built the measuring files?

Only one thing may be other: the line "#748 temporary" in config/scripts/build_android.sh is gone. Code 1 for everything else."""

import subprocess
import sys

FILE, MARK = "config/scripts/build_android.sh", "#748 temporary"


def git(*words):
    return subprocess.run(["git", *words], capture_output=True, text=True, check=True).stdout


def problems(built, final):
    changed = git("diff", "--name-only", "--no-renames", built, final).split("\n")[:-1]
    out = [f"{one} is other than in the built tree" for one in changed if one != FILE]
    before, after = (git("show", f"{one}:{FILE}").splitlines(keepends=True) for one in (built, final))
    marked = [line for line in before if MARK in line]
    if len(marked) != 1:
        out.append(f"{len(marked)} lines with {MARK} in the built tree, not 1")
    if after != [line for line in before if MARK not in line]:
        out.append(f"{FILE} differs by more, or by less, than the temporary line")
    return out


if __name__ == "__main__":
    built, final = sys.argv[1], (sys.argv[2:] or ["HEAD"])[0]
    found = problems(built, final)
    print("\n".join(f"OTHER: {one}" for one in found) or f"the same tree as {built}, but for the temporary line")
    sys.exit(1 if found else 0)
