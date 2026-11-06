#!/usr/bin/env python3
"""Run each control query over an evidence database and write the results.

Every control file holds one SELECT that returns the exceptions: one row per
failing resource, with resource_id and reason as the first two columns. Zero
rows means the control is satisfied.

Outputs in --out-dir:
  report.md                 pass/fail table and the exception rows
  assessment-results.json   OSCAL assessment-results shaped document
  counts.tsv                control_id and exception count, for scripts

Evidence is SYNTHETIC. This is a mapping to SOC 2 criteria, not a SOC 2 report
or attestation.
"""
import argparse
import csv
import hashlib
import json
import re
import sqlite3
import sys
import uuid
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAMESPACE = uuid.UUID("6f0c2d54-3b1e-4d7a-8a52-1c9e7b3a5d10")
OSCAL_VERSION = "1.1.2"
PROP_NS = "urn:soc2-controls-as-code"
MAX_ROWS_IN_REPORT = 20
DISCLAIMER = "Synthetic evidence. A mapping to SOC 2 criteria, not a SOC 2 report or attestation."


def die(message):
    print(f"run_controls: {message}", file=sys.stderr)
    sys.exit(2)


def read_controls(tsv):
    with open(tsv, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    if not rows:
        die(f"no controls listed in {tsv}")
    for row in rows:
        row["path"] = Path(tsv).parent / row["sql_file"]
        if not row["path"].is_file():
            die(f"{row['control_id']}: missing SQL file {row['sql_file']}")
    return rows


def parse_header(text):
    head = {}
    for line in text.splitlines():
        if not line.startswith("--"):
            break
        m = re.match(r"--\s*([a-z_]+):\s*(.*)$", line)
        if m:
            head[m.group(1)] = m.group(2).strip()
    return head


def evaluate(conn, ctl):
    raw = ctl["path"].read_bytes()
    try:
        cur = conn.execute(raw.decode("utf-8"))
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description] if cur.description else []
    except sqlite3.Error as exc:
        die(f"{ctl['control_id']}: SQL error: {exc}")
    if cols[:2] != ["resource_id", "reason"]:
        die(f"{ctl['control_id']}: first columns must be resource_id, reason (got {cols[:2]})")
    head = parse_header(raw.decode("utf-8"))
    return {
        "control_id": ctl["control_id"],
        "tsc_id": ctl["tsc_id"],
        "title": head.get("title", ""),
        "rule": head.get("rule", ""),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "rows": [(str(r[0]), str(r[1])) for r in rows],
    }


def cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def iso(as_of):
    return datetime.strptime(as_of, "%Y-%m-%d %H:%M:%S").strftime("%Y-%m-%dT%H:%M:%SZ")


def make_uuid(*parts):
    return str(uuid.uuid5(NAMESPACE, "|".join(parts)))


def render_report(results, meta):
    passing = sum(1 for r in results if not r["rows"])
    total = len(results)
    lines = [
        "# SOC 2 controls as code: assessment report",
        "",
        f"Dataset: {meta['dataset']} (SYNTHETIC evidence)  ",
        f"As of: {meta['as_of']} UTC  ",
        f"Result: {passing} of {total} controls pass; "
        f"{sum(len(r['rows']) for r in results)} exceptions in total.",
        "",
        f"> {DISCLAIMER}",
        "",
        "| Control | TSC | Status | Exceptions | Rule |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        status = "PASS" if not r["rows"] else "FAIL"
        lines.append(f"| {r['control_id']} | {r['tsc_id']} | {status} | {len(r['rows'])} | {cell(r['rule'])} |")
    failing = [r for r in results if r["rows"]]
    if failing:
        lines += ["", "## Exceptions"]
    for r in failing:
        lines += ["", f"### {r['control_id']} ({r['tsc_id']})", "",
                  "| resource_id | reason |", "|---|---|"]
        for rid, reason in r["rows"][:MAX_ROWS_IN_REPORT]:
            lines.append(f"| {cell(rid)} | {cell(reason)} |")
        extra = len(r["rows"]) - MAX_ROWS_IN_REPORT
        if extra > 0:
            lines.append(f"| ... | {extra} more |")
    return "\n".join(lines) + "\n"


def render_oscal(results, meta):
    when = iso(meta["as_of"])
    dataset = meta["dataset"]
    observations, findings = [], []
    for r in results:
        count = len(r["rows"])
        state = "satisfied" if count == 0 else "not-satisfied"
        props = [
            {"name": "control-id", "value": r["control_id"], "ns": PROP_NS},
            {"name": "tsc-id", "value": r["tsc_id"], "ns": PROP_NS},
            {"name": "exception-count", "value": str(count), "ns": PROP_NS},
            {"name": "evidence-query-sha256", "value": r["sha256"], "ns": PROP_NS},
        ]
        obs_id = make_uuid("observation", dataset, r["control_id"], r["sha256"])
        sample = ", ".join(rid for rid, _ in r["rows"][:5]) or "none"
        observations.append({
            "uuid": obs_id,
            "title": f"{r['control_id']} evidence query result",
            "description": f"Query for {r['control_id']} returned {count} exception rows "
                           f"over {dataset} synthetic evidence.",
            "methods": ["TEST"],
            "collected": when,
            "props": props,
            "relevant-evidence": [{"description": f"First exception resource ids: {sample}"}],
        })
        findings.append({
            "uuid": make_uuid("finding", dataset, r["control_id"], r["sha256"]),
            "title": f"{r['control_id']}: {r['title']}",
            "description": r["rule"],
            "target": {
                "type": "objective-id",
                "target-id": r["control_id"],
                "status": {"state": state},
            },
            "related-observations": [{"observation-uuid": obs_id}],
            "props": [p for p in props if p["name"] in ("tsc-id", "exception-count", "evidence-query-sha256")],
        })
    return {
        "assessment-results": {
            "uuid": make_uuid("assessment-results", dataset, meta["as_of"]),
            "metadata": {
                "title": "SOC 2 controls as code: assessment results (SYNTHETIC evidence)",
                "last-modified": when,
                "version": "1.0.0",
                "oscal-version": OSCAL_VERSION,
                "props": [
                    {"name": "dataset", "value": dataset, "ns": PROP_NS},
                    {"name": "synthetic", "value": "true", "ns": PROP_NS},
                ],
                "remarks": DISCLAIMER,
            },
            "import-ap": {"href": "controls.tsv"},
            "results": [{
                "uuid": make_uuid("result", dataset, meta["as_of"]),
                "title": f"Control test results, {dataset} dataset",
                "description": "One SQL query per control; the rows returned are the exceptions.",
                "start": when,
                "end": when,
                "reviewed-controls": {
                    "control-selections": [{
                        "include-controls": [{"control-id": r["control_id"]} for r in results],
                    }],
                },
                "observations": observations,
                "findings": findings,
            }],
        }
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--db", required=True)
    parser.add_argument("--tsv", default=str(ROOT / "controls.tsv"))
    parser.add_argument("--out-dir", default="out")
    args = parser.parse_args(argv)

    controls = read_controls(Path(args.tsv))
    db = Path(args.db).resolve()
    if not db.is_file():
        die(f"database not found: {args.db}")
    conn = sqlite3.connect(f"{db.as_uri()}?mode=ro", uri=True)
    try:
        meta = dict(conn.execute("SELECT key, value FROM meta"))
    except sqlite3.Error as exc:
        die(f"evidence database has no usable meta table: {exc}")
    for key in ("as_of", "dataset"):
        if key not in meta:
            die(f"meta table lacks {key}")
    results = [evaluate(conn, ctl) for ctl in controls]
    conn.close()

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.md").write_text(render_report(results, meta), encoding="utf-8")
    doc = render_oscal(results, meta)
    (out / "assessment-results.json").write_text(
        json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    counts = ["control_id\texceptions"] + [f"{r['control_id']}\t{len(r['rows'])}" for r in results]
    (out / "counts.tsv").write_text("\n".join(counts) + "\n", encoding="utf-8")
    failing = sum(1 for r in results if r["rows"])
    print(f"{len(results) - failing} of {len(results)} controls pass ({meta['dataset']}, SYNTHETIC)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
