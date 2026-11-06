"""Shared helpers. Tests drive the command line tools, not their internals."""
import csv
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SEED = 7
TSV = ROOT / "controls.tsv"
TSV_HEADER = ["control_id", "tsc_id", "sql_file", "expected_clean", "expected_planted"]


def run_py(script, *args, cwd=ROOT):
    """Run a repo python script as a subprocess; returns CompletedProcess."""
    cmd = [sys.executable, "-P", str(script), *[str(a) for a in args]]
    return subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)


def load_controls(tsv=TSV):
    """Rows of controls.tsv as dicts; empty list if the file is absent."""
    if not Path(tsv).is_file():
        return []
    with open(tsv, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def generate(out_dir, seed=SEED):
    proc = run_py(ROOT / "gen_evidence.py", "--seed", seed, "--out", out_dir)
    assert proc.returncode == 0, proc.stderr
    return Path(out_dir)


def run_controls(db, out_dir, tsv=TSV):
    proc = run_py(ROOT / "run_controls.py", "--db", db, "--tsv", tsv, "--out-dir", out_dir)
    assert proc.returncode == 0, proc.stderr
    return Path(out_dir)


def read_counts(out_dir):
    counts = {}
    lines = (Path(out_dir) / "counts.tsv").read_text(encoding="utf-8").splitlines()
    for line in lines[1:]:
        cid, n = line.split("\t")
        counts[cid] = int(n)
    return counts


@pytest.fixture(scope="session")
def dbs(tmp_path_factory):
    return generate(tmp_path_factory.mktemp("evidence"))


@pytest.fixture(scope="session")
def results(dbs, tmp_path_factory):
    """Run every control over both datasets once; map dataset -> out dir."""
    out = {}
    for name in ("clean", "planted"):
        out[name] = run_controls(dbs / f"{name}.db", tmp_path_factory.mktemp(f"out_{name}"))
    return out
