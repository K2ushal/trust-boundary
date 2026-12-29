# TrustBoundary

[Runtime verification](verification.md) · [192 SQLite operations](reports/enforcement.csv)

Two independent implementations agree on 288 policy checks. Executing the permissions in SQLite shows how correct enforcement can preserve a policy mistake.

**Does moving a reviewer to a new team actually remove their old editing rights?**

In this fictional publishing directory, Ben's role says reviewer. An old group membership still grants editing rights. That single mismatch also breaks the rule that editors must not approve their own work. Four failed checks trace back to three independent configuration choices.

[Directory fixture](directory.json) · [Decision engine](lab.py) · [Full audit and rollout](reports/results.json) · [Tests](tests/test_lab.py)

![Interactive directory review showing the discrepancies and their retest](reports/preview.png)

## Read the evidence

Open the offline report and select Ben's edit decision. The recorded path follows alumni, legacy, studio and editors. A repeated reference between alumni and legacy does not stall the traversal. Filtering for Ben also shows the conflicting duties.

| Observation on 1 July 2026 | Why the result matters | Controlled change |
| --- | --- | --- |
| Ben can edit and approve | One extra permission creates two failed checks | Remove the old team membership |
| Nia can still edit | An expired exception survived its 1 June deadline | Honour the exclusive expiry date |
| Kai cannot approve | A stale denial prevents expected work | Remove that specific denial |

After the three changes all 36 checks match the same reference contract. The experiment evaluates every subset of the three changes. Only the full set clears the seeded discrepancies. See the rollout array in the JSON for the unresolved identities and actions in each of the eight configurations.

## How it works

1. Compute expected permissions from the written role table. An inactive identity gets none.
2. Traverse memberships breadth first and keep one shortest explanation per group. A visited set terminates cycles.
3. Combine inherited grants with temporary exceptions. Inactivity overrides all grants. A specific denial wins over an allow.
4. Compare four actions and two prohibited combinations per identity. Keep missing permissions separate from excessive ones.
5. Repeat after changing the directory and date enforcement. The same role table remains the reference throughout.

The traversal visits at most one copy of each group before expanding its parents. Retaining full paths costs additional memory proportional to their lengths. Each witness explains one route. It does not exhaust all possible routes.

## A useful counterexample

In a local copy give visitors the release action in directory.json. Regenerate the report. The three controls should leave an unrelated mismatch visible. The test suite also checks that behaviour, along with cycles, inactivity, role changes, conflicting rules and the expiry boundary.

## Scope

This is a synthetic identity-policy assessment. The group model is inspired by enterprise directories. It does not connect to Active Directory, emulate Windows access tokens or implement Windows ACL ordering. The role contract is an assumption supplied by the exercise. A clean comparison cannot establish that the contract itself is appropriate.

## Run it

[Download the repository](https://github.com/K2ushal/trust-boundary/archive/refs/heads/main.zip), extract it and open **reports/index.html** in a browser. Filter rows, select a result in the first column and inspect its evidence. Save JSON exports the complete report.

For a fresh run use Python 3.12 from the project directory. No packages, account, network connection or API keys are needed.

~~~sh
python -m unittest discover -v
python lab.py --check
python lab.py
~~~

The first command runs the tests. The second rebuilds the data in memory and checks the published artifacts byte for byte. The last refreshes the generated reports. The preview image is illustrative and is excluded from the byte comparison.
