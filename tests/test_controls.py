import re
import shutil
import sqlite3

import pytest

from conftest import (ROOT, SEED, TSV_HEADER, generate, load_controls, read_counts,
                      run_controls, run_py)

CONTROLS = load_controls()
IDS = [c["control_id"] for c in CONTROLS]
TSC_RE = re.compile(r"^(CC[1-9]\.[1-9]|A1\.[1-3])$")
MAPPING_NOTE = ("criterion id per AICPA TSC 2017 (revised points of focus 2022); "
                "titles paraphrased; mapping, not an attestation")
REQUIRED_TSC = {"CC1.4", "CC6.1", "CC6.2", "CC6.3", "CC6.6", "CC7.2", "CC7.3",
                "CC7.4", "CC8.1", "CC9.2", "A1.2"}


def test_tsv_wellformed():
    # covers: R1
    first = (ROOT / "controls.tsv").read_text(encoding="utf-8").splitlines()[0]
    assert first.split("\t") == TSV_HEADER
    assert len(CONTROLS) >= 10
    assert len(set(IDS)) == len(IDS)
    for c in CONTROLS:
        assert TSC_RE.match(c["tsc_id"]), c
        assert (ROOT / c["sql_file"]).is_file(), c
        assert c["expected_clean"] == "0", c
        assert int(c["expected_planted"]) >= 1, c
    assert REQUIRED_TSC <= {c["tsc_id"] for c in CONTROLS}


def test_no_orphan_sql_files():
    # covers: R1
    listed = {c["sql_file"] for c in CONTROLS}
    on_disk = {f"controls/{p.name}" for p in (ROOT / "controls").glob("*.sql")}
    assert on_disk and on_disk == listed


@pytest.mark.parametrize("ctl", CONTROLS, ids=IDS)
def test_header_carries_tsc_id(ctl):
    # covers: R1
    text = (ROOT / ctl["sql_file"]).read_text(encoding="utf-8")
    head = {}
    for line in text.splitlines():
        if not line.startswith("--"):
            break
        m = re.match(r"--\s*([a-z_]+):\s*(.*)$", line)
        if m:
            head[m.group(1)] = m.group(2).strip()
    assert head.get("control_id") == ctl["control_id"]
    assert head.get("tsc_id") == ctl["tsc_id"]
    assert head.get("title") and head.get("rule")
    assert head.get("mapping") == MAPPING_NOTE
    assert "synthetic" in head.get("evidence", "").lower()


@pytest.mark.parametrize("ctl", CONTROLS, ids=IDS)
def test_sql_is_one_statement_ending_in_semicolon(ctl):
    # covers: R1
    lines = (ROOT / ctl["sql_file"]).read_text(encoding="utf-8").splitlines()
    body = [ln for ln in lines if not ln.startswith("--")]
    assert body[-1].rstrip().endswith(";")
    assert "\n".join(body).count(";") == 1


@pytest.mark.parametrize("ctl", CONTROLS, ids=IDS)
def test_clean_data_passes(ctl, results):
    # covers: R2
    assert read_counts(results["clean"])[ctl["control_id"]] == int(ctl["expected_clean"]) == 0


@pytest.mark.parametrize("ctl", CONTROLS, ids=IDS)
def test_planted_exceptions_detected(ctl, results):
    # covers: R3
    got = read_counts(results["planted"])[ctl["control_id"]]
    assert got == int(ctl["expected_planted"])


@pytest.mark.parametrize("ctl", CONTROLS, ids=IDS)
def test_exception_rows_name_resource_and_reason(ctl, dbs):
    # covers: R3
    sql = (ROOT / ctl["sql_file"]).read_text(encoding="utf-8")
    conn = sqlite3.connect(f"file:{dbs / 'planted.db'}?mode=ro", uri=True)
    cur = conn.execute(sql)
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    conn.close()
    assert cols[:2] == ["resource_id", "reason"]
    assert rows
    assert all(r[0] and r[1] for r in rows)
    assert len({r[0] for r in rows}) == len(rows)


def test_counts_independent_of_seed(tmp_path):
    # covers: R3
    other = generate(tmp_path / "ev", seed=11)
    for name in ("clean", "planted"):
        counts = read_counts(run_controls(other / f"{name}.db", tmp_path / f"o_{name}"))
        want = {c["control_id"]: int(c[f"expected_{name}"]) for c in CONTROLS}
        assert counts == want


def _dump(path):
    conn = sqlite3.connect(path)
    text = "\n".join(conn.iterdump())
    conn.close()
    return text


def test_generator_deterministic_and_seed_sensitive(tmp_path):
    # covers: R6
    a = generate(tmp_path / "a", seed=SEED)
    b = generate(tmp_path / "b", seed=SEED)
    c = generate(tmp_path / "c", seed=SEED + 1)
    for name in ("clean", "planted"):
        assert _dump(a / f"{name}.db") == _dump(b / f"{name}.db")
    assert _dump(a / "clean.db") != _dump(c / "clean.db")


def test_planted_is_clean_plus_exceptions(dbs):
    # covers: R6
    def n(db):
        conn = sqlite3.connect(db)
        total = sum(conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                    for t in ("users", "roles", "alerts", "changes", "deploys", "vendors"))
        conn.close()
        return total
    assert n(dbs / "planted.db") > n(dbs / "clean.db")


def test_evidence_labelled_synthetic(dbs):
    # covers: R6
    for name in ("clean", "planted"):
        conn = sqlite3.connect(dbs / f"{name}.db")
        meta = dict(conn.execute("SELECT key, value FROM meta"))
        conn.close()
        assert meta["synthetic"] == "true"
        assert meta["dataset"] == name
        assert "synthetic" in meta["notice"].lower()
        assert re.match(r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d$", meta["as_of"])


def test_runner_fails_on_broken_sql(dbs, tmp_path):
    # covers: R7
    (tmp_path / "controls").mkdir()
    (tmp_path / "controls" / "bad.sql").write_text("SELECT nope FROM nowhere;\n")
    tsv = tmp_path / "controls.tsv"
    tsv.write_text("\t".join(TSV_HEADER) + "\nBAD-1\tCC6.1\tcontrols/bad.sql\t0\t1\n")
    proc = run_py(ROOT / "run_controls.py", "--db", dbs / "clean.db", "--tsv", tsv,
                  "--out-dir", tmp_path / "out")
    assert proc.returncode != 0
    assert "BAD-1" in proc.stderr


def test_runner_fails_on_empty_control_list(dbs, tmp_path):
    # covers: R7
    tsv = tmp_path / "controls.tsv"
    tsv.write_text("\t".join(TSV_HEADER) + "\n")
    proc = run_py(ROOT / "run_controls.py", "--db", dbs / "clean.db", "--tsv", tsv,
                  "--out-dir", tmp_path / "out")
    assert proc.returncode != 0


def test_report_lists_every_control(results):
    # covers: R8
    clean = (results["clean"] / "report.md").read_text(encoding="utf-8")
    planted = (results["planted"] / "report.md").read_text(encoding="utf-8")
    n = len(CONTROLS)
    assert f"{n} of {n} controls pass" in clean
    assert f"0 of {n} controls pass" in planted
    for cid in IDS:
        assert cid in clean and cid in planted
    assert "SYNTHETIC" in clean and "SYNTHETIC" in planted
    assert "not a SOC 2 report or attestation" in planted


def test_verify_script_green_and_selftest_kills_every_control():
    # covers: R4
    n = len(CONTROLS)
    proc = __import__("subprocess").run(["bash", str(ROOT / "scripts" / "verify.sh")],
                                        capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "GREEN" in proc.stdout
    proc = __import__("subprocess").run(["bash", str(ROOT / "scripts" / "verify.sh"), "--selftest"],
                                        capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert f"controls killed {n}/{n}" in proc.stdout


def test_verify_goes_red_naming_a_broken_control(tmp_path):
    # covers: R5
    import subprocess
    repo = tmp_path / "repo"
    shutil.copytree(ROOT, repo, ignore=shutil.ignore_patterns(".git", "build", "__pycache__"))
    sql = repo / "controls" / "cc6_1_mfa.sql"
    text = sql.read_text(encoding="utf-8")
    assert "u.status = 'active'" in text
    sql.write_text(text.replace("u.status = 'active'", "1 = 1"), encoding="utf-8")
    proc = subprocess.run(["bash", str(repo / "scripts" / "verify.sh")],
                          capture_output=True, text=True)
    assert proc.returncode == 1
    assert "CC6.1-MFA" in proc.stdout
    assert "RED" in proc.stdout


def test_shellcheck_clean():
    # covers: R12
    import subprocess
    if shutil.which("shellcheck") is None:
        pytest.skip("shellcheck not installed")
    proc = subprocess.run(["shellcheck", str(ROOT / "scripts" / "verify.sh")],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout
