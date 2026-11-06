#!/usr/bin/env python3
"""Single entry point that mirrors CI.

  run_all.py verify      scripts/verify.sh
  run_all.py selftest    scripts/verify.sh --selftest
  run_all.py shellcheck  shellcheck scripts/verify.sh
  run_all.py pytest      the test suite
  run_all.py examples    regenerate examples/ from seed 7 (SYNTHETIC evidence)
  run_all.py all         verify, selftest, shellcheck, pytest in order

Exit status is the first nonzero status, or 0 when every step passed.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = 7


def sh(*cmd):
    return subprocess.run(list(cmd), cwd=ROOT).returncode


def examples():
    build = ROOT / "build"
    rc = sh(sys.executable, "-P", "gen_evidence.py", "--seed", str(SEED), "--out", str(build))
    for name in ("clean", "planted"):
        if rc:
            break
        rc = sh(sys.executable, "-P", "run_controls.py", "--db", str(build / f"{name}.db"),
                "--out-dir", f"examples/{name}")
    return rc


def pytest_step():
    import pytest
    return int(pytest.main([str(ROOT / "tests"), "-q"]))


STEPS = {
    "verify": lambda: sh("bash", "scripts/verify.sh"),
    "selftest": lambda: sh("bash", "scripts/verify.sh", "--selftest"),
    "shellcheck": lambda: sh("shellcheck", "scripts/verify.sh"),
    "pytest": pytest_step,
    "examples": examples,
}


def main(argv):
    if len(argv) != 2 or argv[1] not in {*STEPS, "all"}:
        print(__doc__)
        return 2
    names = ["verify", "selftest", "shellcheck", "pytest"] if argv[1] == "all" else [argv[1]]
    status = 0
    for name in names:
        print(f"== {name}", flush=True)
        rc = STEPS[name]()
        print(f"== {name}: {'ok' if rc == 0 else 'FAILED'}", flush=True)
        status = status or rc
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv))
