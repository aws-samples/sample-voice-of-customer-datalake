---
item: 7.589.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestARunCitingThePersonsReviews::test_an_address_no_account_holds_walks_the_runs_alone_and_records_its_outcome
digest: a421757c4ac41a2eae8e6927c37a5f4ec290a6ec2d8307b747d2cf0b1b10275d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering bucket's erasure, part B (the owner's "Build it first"; the Mac's answer Q3 of 2026-12-13: an issue's text and its authors' logins are reached through an erased review id; TENETS.md D…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestARunCitingThePersonsReviews::test_an_address_no_account_holds_walks_the_runs_alone_and_records_its_outcome
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

person_state reads this run's sources under the wrong key, so the sources this job erased from are lost.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_citations.py b/voc-datalake/lambda/jobs/retention/engineering_citations.py
--- a/voc-datalake/lambda/jobs/retention/engineering_citations.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_citations.py
@@ -57,7 +57,7 @@
     value_hash = run.get('value_hash')
     theirs = [row for row in rows if isinstance(value_hash, str) and value_hash and row.get('value_hash') == value_hash]
     runs = {str(run['run_id']), *(str(row['run_id']) for row in theirs if isinstance(row.get('run_id'), str))}
-    sources = {*(str(source) for source in run.get('erased_sources') or []),
+    sources = {*(str(source) for source in run.get('sources') or []),  # voc-eval break
                *(str(source) for row in theirs if isinstance(row.get('erased_sources'), list)
                  for source in row['erased_sources'] if isinstance(source, str))}
     sources.discard(FEATURE_REQUESTS_SOURCE)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py F  [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py:295: in test_an_address_no_account_holds_walks_the_runs_alone_and_records_its_outcome
E   AssertionError: assert {'ws/default/...diff': 1, ...} == {'ws/default/...0001.json': 1}
E     
E     Omitting 1 identical items, use -vv to show
E     Left contains 5 more items:
E     {'ws/default/reports/01JE00000000000000000000C1/goal/run/v0001.json': 1,
E      'ws/default/runs/01JE00000000000000000000C1/fixer-0/commits/abc123/_kiro/attempt-1/session.tgz': 1,
E      'ws/default/runs/01JE00000000000000000000C1/fixer-0/commits/abc123/_patches/attempt-1/patch.diff': 1,
E      'ws/default/runs/01JE00000000000000000000C1/fixer-0/commits/abc123/_transcripts/attempt-1/0001.jsonl': 1,
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestARunCitingThePersonsReviews::test_an_address_no_account_holds_walks_the_runs_alone_and_records_its_outcome
```

## Green

After `engineering_citations.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An address no account holds walks the runs alone and records its outcome.
- **Real path.** The real retention handler's engineering phases (lambda/jobs/retention/engineering_actors.py, engineering_citations.py, engineering_lineage.py, board_ballots.py) run over moto's tables and bucket, and M2's own script; only the clock and the directory are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (person_state reads this run's sources under the wrong key, so the sources this job erased from are lost), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.589.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 6345dfc4f, 7af58d4a7 and 93b3aaf01 (as 7.606.00, working), on this same break.
