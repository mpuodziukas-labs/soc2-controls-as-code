"""Shape test for the OSCAL-style assessment-results document.

This checks the fields this project emits and relies on. It is not the NIST
JSON schema; it is a stdlib check of the subset used here.
"""
import copy
import hashlib
import json
import re

import pytest

from conftest import ROOT, load_controls, read_counts

UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[45][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
TIME_RE = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
STATES = {"satisfied", "not-satisfied"}
METHODS = {"EXAMINATION", "INTERVIEW", "TEST"}


def _props(obj):
    return {p["name"]: p["value"] for p in obj.get("props", [])}


def validate(doc, controls):
    """Return a list of problems; empty means the shape is valid."""
    errs = []

    def need(cond, msg):
        if not cond:
            errs.append(msg)

    root = doc.get("assessment-results")
    if not isinstance(root, dict):
        return ["missing assessment-results"]
    need(UUID_RE.match(str(root.get("uuid", ""))), "root uuid")
    meta = root.get("metadata", {})
    for key in ("title", "last-modified", "version", "oscal-version"):
        need(meta.get(key), f"metadata.{key}")
    need(TIME_RE.match(str(meta.get("last-modified", ""))), "metadata.last-modified format")
    need(root.get("import-ap", {}).get("href"), "import-ap.href")
    results = root.get("results")
    need(isinstance(results, list) and len(results) == 1, "exactly one result")
    if errs or not isinstance(results, list) or len(results) != 1:
        return errs
    res = results[0]
    for key in ("uuid", "title", "description", "start"):
        need(res.get(key), f"result.{key}")
    need(UUID_RE.match(str(res.get("uuid", ""))), "result uuid")
    need(TIME_RE.match(str(res.get("start", ""))), "result.start format")
    selected = [c.get("control-id")
                for sel in res.get("reviewed-controls", {}).get("control-selections", [])
                for c in sel.get("include-controls", [])]
    need(sorted(selected) == sorted(c["control_id"] for c in controls), "reviewed-controls list")

    observations = res.get("observations", [])
    findings = res.get("findings", [])
    need(len(observations) == len(controls), "one observation per control")
    need(len(findings) == len(controls), "one finding per control")
    obs_by_uuid = {}
    for o in observations:
        need(UUID_RE.match(str(o.get("uuid", ""))), "observation uuid")
        need(o.get("description"), "observation.description")
        need(o.get("methods") and set(o["methods"]) <= METHODS, "observation.methods")
        need(TIME_RE.match(str(o.get("collected", ""))), "observation.collected")
        p = _props(o)
        need(SHA_RE.match(p.get("evidence-query-sha256", "")), "observation sha256")
        need(p.get("exception-count", "").isdigit(), "observation exception-count")
        need(p.get("control-id"), "observation control-id")
        obs_by_uuid[o.get("uuid")] = o
    need(len(obs_by_uuid) == len(observations), "observation uuids unique")

    seen = set()
    for f in findings:
        need(UUID_RE.match(str(f.get("uuid", ""))), "finding uuid")
        need(f.get("title") and f.get("description"), "finding title/description")
        tgt = f.get("target", {})
        need(tgt.get("type") == "objective-id", "finding.target.type")
        need(tgt.get("target-id"), "finding.target.target-id")
        state = tgt.get("status", {}).get("state")
        need(state in STATES, "finding.target.status.state")
        seen.add(tgt.get("target-id"))
        rel = f.get("related-observations", [])
        need(len(rel) == 1 and rel[0].get("observation-uuid") in obs_by_uuid,
             "finding related-observations resolves")
        p = _props(f)
        need(SHA_RE.match(p.get("evidence-query-sha256", "")), "finding sha256")
        need(p.get("exception-count", "").isdigit(), "finding exception-count")
        if p.get("exception-count", "").isdigit():
            need((int(p["exception-count"]) == 0) == (state == "satisfied"),
                 "state agrees with exception count")
        if rel and rel[0].get("observation-uuid") in obs_by_uuid:
            op = _props(obs_by_uuid[rel[0]["observation-uuid"]])
            need(op.get("control-id") == tgt.get("target-id"), "observation matches finding control")
            need(op.get("exception-count") == p.get("exception-count"), "counts agree")
    need(seen == {c["control_id"] for c in controls}, "findings cover every control")
    return errs


def _load(out_dir):
    return json.loads((out_dir / "assessment-results.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", ["clean", "planted"])
def test_oscal_shape_valid(name, results):
    # covers: R9
    assert validate(_load(results[name]), load_controls()) == []


@pytest.mark.parametrize("name", ["clean", "planted"])
def test_oscal_content_matches_controls(name, results):
    # covers: R9
    doc = _load(results[name])["assessment-results"]["results"][0]
    counts = read_counts(results[name])
    by_id = {c["control_id"]: c for c in load_controls()}
    for f in doc["findings"]:
        cid = f["target"]["target-id"]
        p = _props(f)
        assert int(p["exception-count"]) == counts[cid]
        state = "satisfied" if counts[cid] == 0 else "not-satisfied"
        assert f["target"]["status"]["state"] == state
        sha = hashlib.sha256((ROOT / by_id[cid]["sql_file"]).read_bytes()).hexdigest()
        assert p["evidence-query-sha256"] == sha


def test_oscal_marks_synthetic(results):
    # covers: R9
    doc = _load(results["planted"])["assessment-results"]
    props = _props(doc["metadata"])
    assert props["synthetic"] == "true"
    assert props["dataset"] == "planted"
    assert "attestation" in doc["metadata"]["remarks"]


def test_validator_rejects_broken_documents(results):
    # covers: R9
    good = _load(results["planted"])
    controls = load_controls()
    assert validate(good, controls) == []

    bad = copy.deepcopy(good)
    del bad["assessment-results"]["results"][0]["findings"][0]["target"]["status"]
    assert validate(bad, controls)

    bad = copy.deepcopy(good)
    bad["assessment-results"]["results"][0]["findings"][0]["target"]["status"]["state"] = "maybe"
    assert validate(bad, controls)

    bad = copy.deepcopy(good)
    bad["assessment-results"]["results"][0]["observations"].pop()
    assert validate(bad, controls)

    bad = copy.deepcopy(good)
    for p in bad["assessment-results"]["results"][0]["observations"][0]["props"]:
        if p["name"] == "evidence-query-sha256":
            p["value"] = "abc"
    assert validate(bad, controls)

    bad = copy.deepcopy(good)
    bad["assessment-results"]["results"][0]["findings"][0]["related-observations"][0][
        "observation-uuid"] = "00000000-0000-4000-8000-000000000000"
    assert validate(bad, controls)
