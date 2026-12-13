---
item: 7.589.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestARunCitingThePersonsReviews::test_a_run_citing_only_another_persons_erased_review_keeps_every_object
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestARunCitingThePersonsReviews::test_a_run_citing_only_another_persons_erased_review_keeps_every_object
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

cites() returns true for any tombstone it finds, without checking the run that wrote it against the person's runs.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_citations.py b/voc-datalake/lambda/jobs/retention/engineering_citations.py
--- a/voc-datalake/lambda/jobs/retention/engineering_citations.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_citations.py
@@ -88,5 +88,5 @@
                          read_options={'ProjectionExpression': '#sk, #run',
                                        'ExpressionAttributeNames': {'#sk': 'sk', '#run': 'run_id'}})
     runs = set(state['runs'])
-    return any(row.get('run_id') in runs for row in rows)
+    return bool(rows)  # voc-eval break
 
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py F  [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py:138: in test_a_run_citing_only_another_persons_erased_review_keeps_every_object
E   AssertionError: assert {'ws/default/...t/v0001.json'} == {'ws/default/.../triage.json'}
E     
E     Extra items in the right set:
E     'ws/default/runs/01JE00000000000000000000C2/fixer-0/commits/abc123/_transcripts/attempt-1/0001.jsonl'
E     'ws/default/runs/01JE00000000000000000000C2/fixer-0/commits/abc123/_patches/attempt-1/patch.diff'
E     'ws/default/runs/01JE00000000000000000000C2/fixer-0/commits/abc123/_kiro/attempt-1/session.tgz'
E     'ws/default/reports/01JE00000000000000000000C2/goal/run/v0001.json'
E     'ws/default/runs/01JE00000000000000000000C2/triage-0/commits/abc123/_triage/attempt-1/triage.json'
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestARunCitingThePersonsReviews::test_a_run_citing_only_another_persons_erased_review_keeps_every_object
```

## Green

After `engineering_citations.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A run citing only another persons erased review keeps every object.
- **Real path.** The real retention handler's engineering phases (lambda/jobs/retention/engineering_actors.py, engineering_citations.py, engineering_lineage.py, board_ballots.py) run over moto's tables and bucket, and M2's own script; only the clock and the directory are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (cites() returns true for any tombstone it finds, without checking the run that wrote it against the person's runs), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.589.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 6345dfc4f, 7af58d4a7 and 93b3aaf01 (as 7.606.00, working), on this same break.
