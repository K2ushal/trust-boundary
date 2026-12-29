"""Compare an intended role contract with an independent synthetic directory."""

from pathlib import Path
from datetime import date
from copy import deepcopy
from collections import deque
import json
from present import publish
from oracle import independent

ROOT = Path(__file__).resolve().parent


def closure(groups, parents):
    """Shortest membership witnesses, even when legacy data contains a cycle."""
    queue = deque([[g] for g in sorted(groups)])
    paths = {}
    while queue:
        path = queue.popleft()
        group = path[-1]
        if group in paths:
            continue
        paths[group] = path
        queue.extend(path + [p] for p in sorted(parents[group]) if p not in paths)
    return paths


def inspect(data, enforce_expiry=True):
    today = date.fromisoformat(data["as_of"])
    actions = sorted(
        set().union(
            *data["roles"].values(),
            *data["grants"].values(),
            {x["action"] for x in data["temporary"]}
        )
    )
    decisions = {}
    for name, u in data["staff"].items():
        expected = set(data["roles"][u["role"]]) if u["active"] else set()
        paths = closure(u["groups"], data["parents"])
        actual = set()
        for action in actions:
            witnesses = [
                " → ".join(path)
                for group, path in paths.items()
                if action in data["grants"].get(group, [])
            ]
            reason = "No matching grant"
            for grant in data["temporary"]:
                if grant["name"] != name or grant["action"] != action:
                    continue
                if enforce_expiry and date.fromisoformat(grant["until"]) <= today:
                    reason = "Temporary grant expired on " + grant["until"]
                else:
                    witnesses.append("Temporary grant until " + grant["until"])
            if not u["active"]:
                reason = "Inactive identity overrides all memberships"
            elif action in data["denies"].get(name, []):
                reason = "Explicit deny overrides inherited grants"
            elif witnesses:
                actual.add(action)
                reason = " | ".join(witnesses)
            decisions[(name, action)] = {
                "expected": action in expected,
                "observed": action in actual,
                "reason": reason,
                "role": u["role"],
            }
        for pair in data["conflicts"]:
            decisions[(name, " + ".join(pair))] = {
                "expected": False,
                "observed": set(pair) <= actual,
                "reason": "Duties must remain separate. Effective actions: "
                + ", ".join(sorted(actual)),
                "role": u["role"],
            }
    return decisions


def classify(row):
    if row["observed"] == row["expected"]:
        return "Matches"
    return "Excess" if row["observed"] else "Missing"


def configure(data, changes):
    snap = deepcopy(data)
    expiry = False
    for change in changes:
        kind = change["type"]
        if kind == "expire":
            expiry = True
            continue
        actor = change["identity"]
        person = snap["staff"][actor]
        if kind == "remove_membership":
            values = person["groups"]
        elif kind == "remove_deny":
            values = snap["denies"].get(actor, [])
        else:
            raise ValueError("Unknown correction")
        if change["value"] in values:
            values.remove(change["value"])
    return snap, expiry


def rollout(data, plan):
    if len(plan) > 10:
        raise ValueError("Plan is too large for exhaustive subset analysis")
    outcomes = []
    for mask in range(1 << len(plan)):
        chosen = [v for i, v in enumerate(plan) if mask & (1 << i)]
        snap, expiry = configure(data, chosen)
        decisions = inspect(snap, expiry)
        if independent(snap, expiry) != {
            k: (v["expected"], v["observed"]) for k, v in decisions.items()
        }:
            raise ValueError("SQL and Python disagree on configuration " + str(mask))
        outstanding = [
            list(k) for k, v in decisions.items() if classify(v) != "Matches"
        ]
        outcomes.append(
            dict(
                changes=[v["title"] for v in chosen],
                remaining=outstanding,
                sql_verified=len(decisions),
            )
        )
    return outcomes


def experiment(data, plan=None):
    if plan is None:
        plan = json.loads((ROOT / "changes.json").read_text())
    combinations = rollout(data, plan)
    clean, expiry = configure(data, plan)
    before = inspect(data, False)
    after = inspect(clean, expiry)
    rows = []
    for key, old in before.items():
        new = after[key]
        if old["expected"] != new["expected"]:
            raise ValueError("Role contract changed")
        name, action = key
        group = "Conflict" if "+" in action and old["observed"] else classify(old)
        rows.append(
            [
                group,
                name,
                action,
                "Allow" if old["expected"] else "Deny",
                "Allow" if old["observed"] else "Deny",
                classify(new),
                {
                    "role": old["role"],
                    "before": old["reason"],
                    "after": new["reason"],
                    "new_decision": "Allow" if new["observed"] else "Deny",
                },
            ]
        )
    rows.sort(key=lambda r: r[0] == "Matches")
    count = sum(r[0] != "Matches" for r in rows)
    remaining = sum(r[5] != "Matches" for r in rows)
    return dict(
        title="TrustBoundary",
        tag="01 · Identity assurance",
        accent="#146854",
        question="Does a role change actually remove the old permissions?",
        intro="Compare the written role policy with effective access in a fictional publishing team. Select a row to trace its decision before and after the changes.",
        metrics=[
            ["Identities", len(data["staff"])],
            ["Policy checks", len(rows)],
            ["Initial discrepancies", count],
            ["After correction", remaining],
        ],
        headings=["Result", "Identity", "Action", "Intended", "Initial", "Retest"],
        rows=rows,
        rollout=combinations,
        note="The initial configuration retains an old membership, ignores expiry and denies a required action. A conflict can be a consequence of a single excess grant. Counts are checks, not separate incidents.",
    )


if __name__ == "__main__":
    publish(ROOT, experiment(json.loads((ROOT / "directory.json").read_text())))
