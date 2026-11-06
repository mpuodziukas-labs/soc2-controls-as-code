#!/usr/bin/env python3
"""Deterministic generator for SYNTHETIC SOC 2 evidence.

Writes two SQLite databases into --out:
  clean.db    evidence that satisfies every control
  planted.db  the same evidence plus a fixed set of planted exceptions

No real data is used anywhere. The same seed always yields the same bytes of
content. The number of planted exceptions per control is fixed by the
construction in plant() and does not depend on the seed.
"""
import argparse
import random
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCHEMA = ROOT / "schema.sql"
AS_OF = datetime(2026, 6, 30, 12, 0, 0)

SYSTEMS = ["aws", "github", "okta", "postgres", "slack"]
BACKUP_REQUIRED = ["aws", "github", "postgres"]
ROLES = ["developer", "read-only", "admin"]
DEPARTMENTS = ["engineering", "support", "finance", "sales", "operations"]
SEVERITIES = ["low", "medium", "high", "critical"]
SOURCES = ["perimeter", "endpoint", "application"]
SLA_SECONDS = {"critical": 3600, "high": 14400, "medium": 86400, "low": 259200}
ACTIVE = [f"u{i:03d}" for i in range(1, 37)]
APPROVERS = ["u007", "u014", "u021", "u028", "u035"]
NOTICE = "SYNTHETIC evidence generated for a demonstration. No real data. Not a SOC 2 report."


def ts(value):
    return value.strftime("%Y-%m-%d %H:%M:%S")


def ago(**kwargs):
    return AS_OF - timedelta(**kwargs)


class Evidence:
    def __init__(self, conn, rng):
        self.conn = conn
        self.rng = rng
        self.counters = {}

    def nid(self, prefix, width=4):
        self.counters[prefix] = self.counters.get(prefix, 0) + 1
        return f"{prefix}{self.counters[prefix]:0{width}d}"

    def ins(self, table, **row):
        cols = ", ".join(row)
        marks = ", ".join("?" for _ in row)
        vals = [ts(v) if isinstance(v, datetime) else v for v in row.values()]
        self.conn.execute(f"INSERT INTO {table} ({cols}) VALUES ({marks})", vals)

    def user(self, user_id, status, hired, training, privileged=0):
        self.ins("users", user_id=user_id, email=f"{user_id}@example.test",
                 department=self.rng.choice(DEPARTMENTS), status=status,
                 is_privileged=privileged, hired_at=hired, training_completed_at=training)

    def request(self, user_id, role, system, requested, approver, approved, status):
        rid = self.nid("rq")
        self.ins("access_requests", request_id=rid, user_id=user_id, role=role, system=system,
                 requested_at=requested, approver=approver, approved_at=approved, status=status)
        return rid

    def grant_row(self, user_id, role, system, granted, request_id, revoked=None):
        gid = self.nid("g")
        self.ins("roles", grant_id=gid, user_id=user_id, role=role, system=system,
                 granted_at=granted, request_id=request_id, revoked_at=revoked)
        return gid

    def grant(self, user_id, system, base, revoked=None):
        """A compliant grant: approved by someone else, before it is granted."""
        rng = self.rng
        role = rng.choice(ROLES)
        requested = base + timedelta(hours=rng.randint(1, 48))
        approved = requested + timedelta(hours=rng.randint(1, 48))
        granted = approved + timedelta(hours=rng.randint(1, 24))
        approver = rng.choice([a for a in APPROVERS if a != user_id])
        rid = self.request(user_id, role, system, requested, approver, approved, "approved")
        return self.grant_row(user_id, role, system, granted, rid, revoked)

    def alert(self, source, severity, raised, triage_s, resolve_s=None, disposition=None):
        aid = self.nid("al")
        triaged = raised + timedelta(seconds=triage_s) if triage_s is not None else None
        resolved = raised + timedelta(seconds=resolve_s) if resolve_s is not None else None
        self.ins("alerts", alert_id=aid, source=source, severity=severity, raised_at=raised,
                 triaged_at=triaged, resolved_at=resolved, disposition=disposition)
        return aid, triaged, resolved

    def incident(self, alert_id, severity, declared, resolved, postmortem):
        iid = self.nid("inc", 3)
        self.ins("incidents", incident_id=iid, alert_id=alert_id, severity=severity,
                 declared_at=declared, resolved_at=resolved, postmortem_at=postmortem,
                 postmortem_ref=f"PM-{iid}" if postmortem else None)

    def change(self, author, approver, approved, tests, merged, title):
        cid = self.nid("c")
        self.ins("changes", change_id=cid, title=title, author=author, approver=approver,
                 approved_at=approved, tests_passed=tests, merged_at=merged)
        return cid

    def deploy(self, change_id, env, deployed, by):
        self.ins("deploys", deploy_id=self.nid("d"), change_id=change_id, environment=env,
                 deployed_at=deployed, deployed_by=by)

    def backup(self, system, taken, status="success"):
        self.ins("backups", backup_id=self.nid("b"), system=system, taken_at=taken, status=status)

    def restore_test(self, system, tested, result="pass"):
        self.ins("restore_tests", test_id=self.nid("rt"), system=system, tested_at=tested,
                 result=result)

    def vendor(self, name, criticality, onboarded, reviewed, reviewer):
        self.ins("vendors", vendor_id=self.nid("v", 3), name=name, criticality=criticality,
                 onboarded_at=onboarded, last_reviewed_at=reviewed, reviewer=reviewer)

    def terminated_user(self, user_id, terminated, hired, revoke_offsets_s):
        """Terminated user with one grant per offset; None offset leaves it unrevoked."""
        self.user(user_id, "terminated", hired, ts(hired + timedelta(days=30)))
        self.ins("terminations", termination_id=self.nid("t", 3), user_id=user_id,
                 terminated_at=terminated, reason=self.rng.choice(["resignation", "layoff"]))
        self.ins("mfa_status", user_id=user_id, method=None, enabled=0, enrolled_at=None)
        for system, offset in zip(self.rng.sample(SYSTEMS, len(revoke_offsets_s)), revoke_offsets_s):
            revoked = terminated + timedelta(seconds=offset) if offset is not None else None
            self.grant(user_id, system, hired, revoked)


def build_clean(ev):
    rng = ev.rng
    for system in SYSTEMS:
        ev.ins("systems", system=system, backup_required=int(system in BACKUP_REQUIRED))

    # Active users, with MFA, training and compliant grants.
    for i, uid in enumerate(ACTIVE, start=1):
        new_hire = uid == "u036"
        hired = ago(days=10) if new_hire else ago(days=rng.randint(200, 1500), hours=rng.randint(0, 23))
        if new_hire:
            training = None
        elif uid == "u035":
            training = ago(days=365)  # exactly at the 12 month limit: still compliant
        else:
            training = ago(days=rng.randint(10, 300))
        privileged = int(uid in APPROVERS)
        ev.user(uid, "active", hired, training, privileged)
        method = "webauthn" if privileged else rng.choice(["totp", "webauthn", "totp"])
        ev.ins("mfa_status", user_id=uid, method=method, enabled=1,
               enrolled_at=hired + timedelta(days=1))
        chosen = [SYSTEMS[i - 1]] if i <= len(SYSTEMS) else []
        for system in rng.sample(SYSTEMS, rng.randint(0 if chosen else 1, 2)):
            if system not in chosen:
                chosen.append(system)
        for system in chosen:
            ev.grant(uid, system, hired)

    # Terminated users: revoked inside 24h; u037 at exactly 24h (still compliant).
    for k, i in enumerate(range(37, 43)):
        terminated = ago(days=rng.randint(20, 200), hours=rng.randint(0, 23),
                         minutes=rng.randint(0, 59))
        hired = terminated - timedelta(days=rng.randint(100, 800))
        offsets = [86400] if k == 0 else [rng.randint(600, 86399) for _ in range(rng.randint(1, 2))]
        ev.terminated_user(f"u{i:03d}", terminated, hired, offsets)

    # Quarterly access reviews per system; aws is exactly 100 days old (still compliant).
    for system in SYSTEMS:
        latest = 100 if system == "aws" else rng.randint(5, 90)
        for step in range(3):
            done = ago(days=latest + 91 * step)
            ev.ins("access_reviews", review_id=ev.nid("ar", 3), system=system,
                   reviewer=rng.choice(APPROVERS), completed_at=done,
                   period=f"{done.year}Q{(done.month - 1) // 3 + 1}")

    build_alerts(ev)
    build_changes(ev)

    for k in range(8):
        reviewed = ago(days=365) if k == 0 else ago(days=rng.randint(10, 300))
        ev.vendor(f"Vendor {k + 1:02d} (synthetic)", rng.choice(["low", "medium", "high"]),
                  ago(days=rng.randint(400, 1200)), reviewed, rng.choice(APPROVERS))

    # Backups: daily at 02:00 for 14 days; github's newest is exactly 36h old (still compliant).
    for system in BACKUP_REQUIRED:
        for day in range(14):
            if system == "github":
                taken = ago(hours=36) - timedelta(days=day)
            else:
                taken = AS_OF.replace(hour=2) - timedelta(days=day)
            ev.backup(system, taken)
    ev.backup("postgres", ago(days=20), "failed")

    # Restore tests: aws is exactly 90 days old (still compliant).
    ev.restore_test("aws", ago(days=90))
    ev.restore_test("aws", ago(days=30), "fail")
    ev.restore_test("postgres", ago(days=rng.randint(5, 80)))
    ev.restore_test("postgres", ago(days=200))
    ev.restore_test("github", ago(days=rng.randint(5, 80)))


def build_alerts(ev):
    rng = ev.rng
    for _ in range(50):
        source, severity = rng.choice(SOURCES), rng.choice(SEVERITIES)
        raised = ago(days=rng.randint(10, 150), seconds=rng.randint(0, 86399))
        triage = int(SLA_SECONDS[severity] * rng.uniform(0.05, 0.95))
        span = 5 * 86400 if source == "perimeter" and severity in ("high", "critical") else 9 * 86400
        resolve = min(triage + rng.randint(3600, span), int((AS_OF - raised).total_seconds()))
        ev.alert(source, severity, raised, triage, resolve, rng.choice(["false_positive", "benign"]))

    # Edge cases that must stay compliant.
    ev.alert("endpoint", "critical", ago(days=40), 3600, 7200, "benign")        # exactly at SLA
    ev.alert("perimeter", "high", ago(days=30), 600, 7 * 86400, "benign")       # resolved at exactly 7d
    ev.alert("application", "low", ago(minutes=10), None)                       # inside SLA, untriaged
    ev.alert("perimeter", "high", ago(days=2), 900, None, "benign")             # open, inside 7d

    # Alerts that became incidents; the first postmortem lands at exactly 14 days.
    for k in range(8):
        source, severity = rng.choice(SOURCES), rng.choice(["high", "critical"])
        raised = ago(days=rng.randint(40, 150))
        triage = int(SLA_SECONDS[severity] * 0.5)
        resolve = triage + rng.randint(7200, 3 * 86400)
        aid, triaged, resolved = ev.alert(source, severity, raised, triage, resolve, "incident")
        pm_delay = timedelta(days=14) if k == 0 else timedelta(days=rng.randint(1, 13),
                                                              hours=rng.randint(0, 23))
        ev.incident(aid, severity, triaged + timedelta(seconds=rng.randint(600, 3600)),
                    resolved, resolved + pm_delay)
    # Manual incidents: one resolved yesterday (postmortem not yet due), one still open.
    ev.incident(None, "medium", ago(days=3), ago(days=1), None)
    ev.incident(None, "medium", ago(days=2), None, None)


def build_changes(ev):
    rng = ev.rng
    for k in range(40):
        author = rng.choice(ACTIVE)
        approver = rng.choice([u for u in ACTIVE if u != author])
        approved = ago(days=rng.randint(3, 150), hours=rng.randint(0, 23), minutes=rng.randint(0, 59))
        merged = approved + timedelta(minutes=rng.randint(5, 120))
        deployed = approved if k == 0 else merged + timedelta(minutes=rng.randint(5, 60))
        cid = ev.change(author, approver, approved, 1, merged, f"synthetic change {k + 1}")
        ev.deploy(cid, "prod", deployed, rng.choice(ACTIVE))
    for _ in range(10):  # staging deploys need no change record
        ev.deploy(None, "staging", ago(days=rng.randint(1, 100)), rng.choice(ACTIVE))


def plant(ev):
    """Add a fixed set of exceptions. Counts per control are documented inline."""
    c = ev.conn

    # CC6.1-MFA: 3
    c.execute("UPDATE mfa_status SET enabled = 0 WHERE user_id IN ('u003', 'u004')")
    c.execute("DELETE FROM mfa_status WHERE user_id = 'u005'")

    # CC1.4-TRAINING: 3
    c.execute("UPDATE users SET training_completed_at = NULL WHERE user_id = 'u010'")
    c.execute("UPDATE users SET training_completed_at = ? WHERE user_id IN ('u011', 'u012')",
              (ts(ago(days=400)),))

    # CC6.2-PROVISION: 5
    base = ago(days=20)
    ev.grant_row("u010", "developer", "slack", base, None)                       # no request
    rid = ev.request("u011", "developer", "slack", base - timedelta(days=3), "u007", None, "pending")
    ev.grant_row("u011", "developer", "slack", base, rid)                        # not approved
    rid = ev.request("u012", "admin", "slack", base - timedelta(days=3), "u012",
                     base - timedelta(days=2), "approved")
    ev.grant_row("u012", "admin", "slack", base, rid)                            # self-approved
    rid = ev.request("u013", "developer", "slack", base - timedelta(days=3), "u007",
                     base + timedelta(days=1), "approved")
    ev.grant_row("u013", "developer", "slack", base, rid)                        # approved after grant
    rid = ev.request("u015", "developer", "slack", base - timedelta(days=3), "u007",
                     base - timedelta(days=2), "approved")
    ev.grant_row("u014", "developer", "slack", base, rid)                        # request is for another user

    # CC6.3-REMOVAL: 3 (never revoked, 25h, 72h)
    terminated = ago(days=30)
    for uid, offset in (("u043", None), ("u044", 25 * 3600), ("u045", 72 * 3600)):
        ev.terminated_user(uid, terminated, ago(days=400), [offset])

    # CC6.3-REVIEW: 2 (slack never reviewed, github review 130 days old)
    c.execute("DELETE FROM access_reviews WHERE system = 'slack'")
    c.execute("UPDATE access_reviews SET completed_at = ? WHERE system = 'github'", (ts(ago(days=130)),))

    # CC6.6-PERIMETER: 2 (resolved after 9 days, still open after 12 days)
    ev.alert("perimeter", "critical", ago(days=20), 1800, 9 * 86400, "benign")
    ev.alert("perimeter", "critical", ago(days=12), 1200, None, "benign")

    # CC7.2-TRIAGE: 4 (1s late critical, untriaged high, 25h medium, 96h low)
    ev.alert("application", "critical", ago(days=30), 3601, 86400, "benign")
    ev.alert("endpoint", "high", ago(days=3), None, None, None)
    ev.alert("endpoint", "medium", ago(days=25), 25 * 3600, 3 * 86400, "benign")
    ev.alert("application", "low", ago(days=30), 4 * 86400, 6 * 86400, "false_positive")

    # CC7.3-DECLARE: 2 (alerts dispositioned as incidents with no incident record)
    ev.alert("endpoint", "high", ago(days=45), 3600, 2 * 86400, "incident")
    ev.alert("endpoint", "high", ago(days=46), 3600, 2 * 86400, "incident")

    # CC7.4-POSTMORTEM: 3 (two missing, one 20 days late)
    ev.incident(None, "high", ago(days=60), ago(days=40), None)
    ev.incident(None, "high", ago(days=70), ago(days=50), ago(days=30))
    ev.incident(None, "critical", ago(days=40), ago(days=30), None)

    # CC8.1-CHANGE: 5 prod deploys (no change, unapproved, self-approved, tests failed, early deploy)
    when = ago(days=2)
    ev.deploy(None, "prod", when, "u001")
    cid = ev.change("u001", None, None, 1, when, "planted unapproved")
    ev.deploy(cid, "prod", when, "u001")
    cid = ev.change("u001", "u001", when - timedelta(hours=2), 1, when, "planted self-approved")
    ev.deploy(cid, "prod", when, "u001")
    cid = ev.change("u001", "u002", when - timedelta(hours=2), 0, when, "planted tests failed")
    ev.deploy(cid, "prod", when, "u001")
    cid = ev.change("u001", "u002", when + timedelta(hours=1), 1, when, "planted early deploy")
    ev.deploy(cid, "prod", when, "u001")

    # CC9.2-VENDOR: 3 (never reviewed, 400 days, 366 days)
    for name, reviewed in (("Vendor P1 (synthetic)", None),
                           ("Vendor P2 (synthetic)", ts(ago(days=400))),
                           ("Vendor P3 (synthetic)", ts(ago(days=366)))):
        ev.vendor(name, "high", ago(days=900), reviewed, "u007")

    # A1.2-BACKUP: 2 (aws all failed, github newest success 5.5 days old)
    c.execute("UPDATE backups SET status = 'failed' WHERE system = 'aws'")
    c.execute("DELETE FROM backups WHERE system = 'github' AND taken_at > ?", (ts(ago(days=5)),))

    # A1.3-RESTORE: 2 (postgres test 120 days old, aws has no passing test)
    c.execute("UPDATE restore_tests SET tested_at = ? WHERE system = 'postgres'", (ts(ago(days=120)),))
    c.execute("UPDATE restore_tests SET result = 'fail' WHERE system = 'aws'")


def build(kind, seed, path):
    path.unlink(missing_ok=True)
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA.read_text(encoding="utf-8"))
    ev = Evidence(conn, random.Random(seed))
    for key, value in (("as_of", ts(AS_OF)), ("dataset", kind), ("synthetic", "true"),
                       ("seed", str(seed)), ("notice", NOTICE)):
        ev.ins("meta", key=key, value=value)
    build_clean(ev)
    if kind == "planted":
        plant(ev)
    conn.commit()
    conn.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--out", required=True, help="output directory")
    args = parser.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for kind in ("clean", "planted"):
        build(kind, args.seed, out / f"{kind}.db")
        print(f"wrote {out / (kind + '.db')} (SYNTHETIC, seed {args.seed})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
