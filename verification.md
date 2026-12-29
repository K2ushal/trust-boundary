# Does the database enforce the intended decision?

The directory is fictional. The database operations run in a real, disposable SQLite engine. The assessment separates three questions.

1. **Intent** comes from the role table and active status.
2. **Configuration** comes from memberships, denials and grants. Python uses breadth-first traversal. [SQLite](oracle.py) independently uses a recursive common table expression, UNION to terminate cycles and EXCEPT to apply denials.
3. **Enforcement** comes from the observed success or SQLITE_AUTH result of a fixed statement. A connection-local authorizer receives the Python decisions. A separate comparison checks the result against the SQL model. Each identity gets a fresh in-memory connection and statement caching is disabled.

## Findings

[Operation log](reports/enforcement.csv) · [Change plan](changes.json) · [Enforcement code](enforcement.py)

Eight subsets of three declared changes produced 288 agreement checks between the Python and SQL models. Of those, 192 decisions cover direct operations. The other 96 check prohibited combinations, which do not correspond to single database statements. All 192 executed operations matched the configured policy, with 76 allowed and 116 denied.

At baseline three direct operations still disagreed with intent. Ben could edit, Nia could edit and Kai could not approve. Ben's combination of edit and approval was a separate failed duty check. Correct enforcement of an incorrect policy preserved the mistakes. The final configuration cleared all four discrepancies in the fixed fixture.

The CSV mask uses bit values 1, 2 and 4 in change-plan order. Filter for mask 0 or 7 to compare baseline and corrected states. False in sqlite_allowed denotes an observed denial. The policy model does not connect to an identity provider, and no external directory was examined.

## Replication

~~~sh
python -m unittest discover -v
python lab.py --check
python enforcement.py
~~~

The test suite also compares 100 seeded membership graphs with expiry enabled and disabled, including cycles and inactive users. Both implementations share the same input data. Agreement does not validate the written role definitions. The authorizer covers only four fixed teaching statements. It is not a general database access layer.

## Independent exercise

Predict which decisions change if expiry is the only correction. Check mask 2 in the CSV. In a new branch add a fictional reviewer who has only the review group. Write a test that verifies their intended and observed rights across both implementations before looking at the generated report. Explain why membership removal and a denial have different consequences.
