---
item: 7.589.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestTheRulesPartBAdds::test_the_persons_state_refuses_an_audit_past_its_caps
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestTheRulesPartBAdds::test_the_persons_state_refuses_an_audit_past_its_caps
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

person_state refuses an audit at MAX_AUDIT_ROWS rows, not only past it (> to >=).

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_citations.py b/voc-datalake/lambda/jobs/retention/engineering_citations.py
--- a/voc-datalake/lambda/jobs/retention/engineering_citations.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_citations.py
@@ -52,7 +52,7 @@
         'KeyConditionExpression': '#pk = :pk', 'ProjectionExpression': '#run, #hash, #sources', 'ConsistentRead': True,
         'ExpressionAttributeNames': {'#pk': 'pk', '#run': 'run_id', '#hash': 'value_hash', '#sources': 'erased_sources'},
         'ExpressionAttributeValues': {':pk': AUDIT_PK}}, max_items=engineering_lineage.MAX_AUDIT_ROWS + 1)
-    if len(rows) > engineering_lineage.MAX_AUDIT_ROWS:
+    if len(rows) >= engineering_lineage.MAX_AUDIT_ROWS:  # voc-eval break
         raise RuntimeError('The retention audit holds more runs than an erasure reads the citations of')
     value_hash = run.get('value_hash')
     theirs = [row for row in rows if isinstance(value_hash, str) and value_hash and row.get('value_hash') == value_hash]
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py F  [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py:413: in _read_at_the_cap
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py:487: in <lambda>
voc-datalake/lambda/jobs/retention/engineering_citations.py:56: in person_state
E   RuntimeError: The retention audit holds more runs than an erasure reads the citations of
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py:487: in test_the_persons_state_refuses_an_audit_past_its_caps
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py:415: in _read_at_the_cap
E   Failed: refused at the cap: The retention audit holds more runs than an erasure reads the citations of
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestTheRulesPartBAdds::test_the_persons_state_refuses_an_audit_past_its_caps
========================= 1 failed, 1 warning in 0.60s =========================
```

## Green

After `engineering_citations.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The persons state refuses an audit past its caps.
- **Real path.** The real retention handler's engineering phases (lambda/jobs/retention/engineering_actors.py, engineering_citations.py, engineering_lineage.py, board_ballots.py) run over moto's tables and bucket, and M2's own script; only the clock and the directory are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (person_state refuses an audit at MAX_AUDIT_ROWS rows, not only past it (> to >=)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.589.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 6345dfc4f, 7af58d4a7 and 93b3aaf01 (as 7.606.00, working), on this same break.
