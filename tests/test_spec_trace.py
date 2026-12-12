import subprocess
import sys

from conftest import ROOT


def test_every_requirement_is_covered():
    # covers: R14
    proc = subprocess.run([sys.executable, "-P", "tools/spec_trace.py", "SPEC.md", "tests"],
                          capture_output=True, text=True, cwd=ROOT)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "spec-trace: GREEN" in proc.stdout


def test_verify_rejects_unknown_argument():
    # covers: R13
    proc = subprocess.run(["bash", str(ROOT / "scripts" / "verify.sh"), "--bogus"],
                          capture_output=True, text=True)
    assert proc.returncode == 2
    assert "usage: verify.sh [--selftest]" in proc.stderr
