"""Second implementation of the lab contract, using SQLite set operations."""

import sqlite3
from contextlib import closing

SQL = """
WITH RECURSIVE membership(person,team) AS (
  SELECT person,team FROM direct_memberships
  UNION
  SELECT m.person, p.parent FROM membership m JOIN links p ON p.team=m.team
), candidates(person,action) AS (
  SELECT m.person,g.action FROM membership m JOIN grants g USING(team)
  UNION
  SELECT person,action FROM temporary WHERE :expiry=0 OR until_date>:today
), effective(person,action) AS (
  SELECT c.person,c.action FROM candidates c JOIN people p USING(person)
  WHERE p.active=1
  EXCEPT SELECT person,action FROM denials
), intended(person,action) AS (
  SELECT person,action FROM people JOIN entitlements USING(role) WHERE active=1
), actions(action) AS (
  SELECT action FROM entitlements UNION SELECT action FROM grants UNION SELECT action FROM temporary
)
SELECT p.person,a.action,i.action IS NOT NULL,e.action IS NOT NULL
FROM people p CROSS JOIN actions a
LEFT JOIN intended i ON i.person=p.person AND i.action=a.action
LEFT JOIN effective e ON e.person=p.person AND e.action=a.action
UNION ALL
SELECT p.person,k.first_action||' + '||k.second_action,0,
 (x.action IS NOT NULL AND y.action IS NOT NULL)
FROM people p CROSS JOIN conflicts k
LEFT JOIN effective x ON x.person=p.person AND x.action=k.first_action
LEFT JOIN effective y ON y.person=p.person AND y.action=k.second_action
"""


def pairs(mapping):
    return [(x, y) for x, ys in mapping.items() for y in ys]


def independent(data, expiry):
    tables = {
        "people(person,role,active)": [
            (k, v["role"], v["active"]) for k, v in data["staff"].items()
        ],
        "direct_memberships(person,team)": pairs(
            {k: v["groups"] for k, v in data["staff"].items()}
        ),
        "links(team,parent)": pairs(data["parents"]),
        "grants(team,action)": pairs(data["grants"]),
        "temporary(person,action,until_date)": [
            (g["name"], g["action"], g["until"]) for g in data["temporary"]
        ],
        "denials(person,action)": pairs(data["denies"]),
        "entitlements(role,action)": pairs(data["roles"]),
        "conflicts(first_action,second_action)": data["conflicts"],
    }
    with closing(sqlite3.connect(":memory:")) as db:
        for schema, rows in tables.items():
            db.execute("CREATE TABLE " + schema)
            params = ",".join(["?"] * (schema.count(",") + 1))
            db.executemany("INSERT INTO " + schema + " VALUES (" + params + ")", rows)
        return {
            (who, op): (bool(i), bool(e))
            for who, op, i, e in db.execute(
                SQL, {"expiry": expiry, "today": data["as_of"]}
            )
        }
