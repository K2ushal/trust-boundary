"""Observe actual SQLite decisions against four harmless, fixed lab operations."""

import json, sqlite3
from contextlib import closing
from lab import ROOT, configure, inspect
from oracle import independent

OPS = {
    "read": ("SELECT title FROM documents", sqlite3.SQLITE_READ, "documents"),
    "edit": (
        "UPDATE documents SET title='Revised'",
        sqlite3.SQLITE_UPDATE,
        "documents",
    ),
    "approve": ("INSERT INTO approvals VALUES (1)", sqlite3.SQLITE_INSERT, "approvals"),
    "release": ("INSERT INTO releases VALUES (1)", sqlite3.SQLITE_INSERT, "releases"),
}


def enforce(user, matrix):
    with closing(sqlite3.connect(":memory:", cached_statements=0)) as db:
        db.executescript("""
        CREATE TABLE documents(title TEXT);
        INSERT INTO documents VALUES ('Draft');
        CREATE TABLE approvals(doc INTEGER);
        CREATE TABLE releases(doc INTEGER);
        """)
        allowed = {
            (code, table)
            for op, (_, code, table) in OPS.items()
            if matrix[(user, op)]["observed"]
        }

        def decide(code, table, column, schema, context):
            if code in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_TRANSACTION):
                return sqlite3.SQLITE_OK
            return (
                sqlite3.SQLITE_OK if (code, table) in allowed else sqlite3.SQLITE_DENY
            )

        db.set_authorizer(decide)
        for action, (statement, _, _) in OPS.items():
            try:
                db.execute(statement).fetchall()
            except sqlite3.DatabaseError as exc:
                if exc.sqlite_errorcode != sqlite3.SQLITE_AUTH:
                    raise
                yield action, False
            else:
                yield action, True


def run():
    fixture = json.loads((ROOT / "directory.json").read_text())
    plan = json.loads((ROOT / "changes.json").read_text())
    rows = []
    for mask in range(1 << len(plan)):
        data, expiry = configure(
            fixture, [v for i, v in enumerate(plan) if mask & (1 << i)]
        )
        sql = independent(data, expiry)
        matrix = inspect(data, expiry)
        for user in data["staff"]:
            for op, allowed in enforce(user, matrix):
                intended, configured = sql[user, op]
                if configured != allowed:
                    raise ValueError((mask, user, op))
                rows.append([mask, user, op, intended, configured, allowed])
    return rows


if __name__ == "__main__":
    import csv, sys, io

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(
        ["mask", "identity", "operation", "intended", "configured", "sqlite_allowed"]
    )
    rows = run()
    writer.writerows(rows)
    dest = ROOT / "reports/enforcement.csv"
    if "--record" in sys.argv:
        dest.write_text(buf.getvalue())
    if dest.read_text() != buf.getvalue():
        raise SystemExit("Observed decisions changed")
    print(len(rows), "operations,", sum(r[-1] for r in rows), "allowed")
