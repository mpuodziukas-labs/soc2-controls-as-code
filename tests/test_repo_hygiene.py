import re

from conftest import ROOT, generate, load_controls, run_controls

CONTROLS = load_controls()
TEXT_SUFFIXES = {".md", ".sql", ".py", ".sh", ".tsv", ".yml", ".json", ".ini", ".txt"}
EM_DASH = chr(0x2014)


def _text_files():
    skip = {".git", "build", "__pycache__"}
    for p in ROOT.rglob("*"):
        if p.is_file() and not (set(p.relative_to(ROOT).parts) & skip):
            if p.suffix in TEXT_SUFFIXES or p.name in ("LICENSE", ".gitignore"):
                yield p


def test_no_em_dashes_anywhere():
    # covers: R11
    files = list(_text_files())
    assert files
    bad = [str(p.relative_to(ROOT)) for p in files if EM_DASH in p.read_text(encoding="utf-8")]
    assert bad == []


def test_readme_has_required_sections():
    # covers: R11
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    for needle in ("synthetic evidence; a mapping to SOC 2 criteria, not a SOC 2 report or attestation",
                   "Inspired by", "strongdm/comply", "getprobo/probo", "turbot/steampipe",
                   "prowler-cloud/prowler", "IBM/compliance-trestle", "usnistgov/OSCAL",
                   "60 seconds", "planted"):
        assert needle in text, needle


def test_readme_table_matches_controls_and_counts():
    # covers: R11
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    n = len(CONTROLS)
    for c in CONTROLS:
        row = [ln for ln in text.splitlines() if ln.startswith("|") and c["control_id"] in ln]
        assert row, c["control_id"]
        assert c["tsc_id"] in row[0]
    total = sum(int(c["expected_planted"]) for c in CONTROLS)
    assert f"controls killed {n}/{n}" in text
    assert f"{total} planted exceptions" in text


def test_readme_plain_and_portable():
    # covers: R11
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    for needle in ("/" + "Users/", "/private/", "/tmp/", "C:\\"):
        assert needle not in text
    assert not re.search("|".join(["cl" + "aude", "anth" + "ropic", "g" + "pt", "co" + "pilot", "open" + "ai"]), text, re.I)


def test_license_and_ci_present():
    # covers: R11
    lic = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in lic and "Michael Puodziukas" in lic and "2026" in lic
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "scripts/verify.sh" in ci and "pytest" in ci and "--selftest" in ci


def test_checked_in_examples_match_fresh_output(tmp_path):
    # covers: R10
    ev = generate(tmp_path / "ev")
    for name in ("clean", "planted"):
        out = run_controls(ev / f"{name}.db", tmp_path / name)
        for fname in ("report.md", "assessment-results.json"):
            want = (ROOT / "examples" / name / fname).read_text(encoding="utf-8")
            got = (out / fname).read_text(encoding="utf-8")
            assert got == want, f"examples/{name}/{fname} is stale; regenerate it"
