---
item: 7.375.00
test: voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_freeze_row_is_read_strongly_consistent_its_keys_only
digest: ba2682d59c92153b9b2547b3b8f491594842294db3778a1ccc4bde111b9ad4e3
verdict: ACCEPT
evaluator: voc-eval/240
author: voc-mp-d/author
sha: 1454d1a9e
tree: a272131cb28734abf6d7b950c1aa7d208d682370
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The memory scanner and memory retention leave the deployment's sessions and memories while the migration's freeze is set (3h-M3s-3, "The scheduled jobs" in quiescence); each workspace's still go.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_freeze_row_is_read_strongly_consistent_its_keys_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

The freeze row is read eventually consistent.

```diff
diff --git a/voc-datalake/lambda/shared/migration_freeze.py b/voc-datalake/lambda/shared/migration_freeze.py
--- a/voc-datalake/lambda/shared/migration_freeze.py
+++ b/voc-datalake/lambda/shared/migration_freeze.py
@@ -24,6 +24,6 @@
 def deployment_frozen(workspaces: Any) -> bool:
     """Whether M3's freeze row is set: one strongly consistent GetItem of its key, its keys only. A failed read raises
     (never read as not frozen: a job that cannot tell skips nothing silently, it fails and is retried)."""
-    response = workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=True,
+    response = workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=False,
                                    ProjectionExpression=', '.join(FREEZE_READ_ATTRIBUTES))
     return bool(response.get('Item'))
```

## Red

```
collected 1 item
voc-datalake/lambda/memory/test/test_freeze_skips.py F                   [100%]
voc-datalake/lambda/memory/test/test_freeze_skips.py:199: in test_a_freeze_row_is_read_strongly_consistent_its_keys_only
E   assert '{"Consistent...n": "pk, sk"}' == '{"Consistent...n": "pk, sk"}'
E     
E     - {"ConsistentRead": true, "Key": {"pk": "MIGRATION#freeze", "sk": "freeze"}, "ProjectionExpression": "pk, sk"}
E     ?                    ^^^
E     + {"ConsistentRead": false, "Key": {"pk": "MIGRATION#freeze", "sk": "freeze"}, "ProjectionExpression": "pk, sk"}
E     ?                    ^^^^
FAILED voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_freeze_row_is_read_strongly_consistent_its_keys_only
========================= 1 failed, 1 warning in 0.13s =========================
```

## Green

After `migration_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/memory/test/test_freeze_skips.py .                   [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/lambda/memory/test/test_freeze_skips.py .                   [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/lambda/memory/test/test_freeze_skips.py .                   [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A freeze row is read strongly consistent its keys only.
- **Real path.** The real memory scanner and retention handlers (`lambda/memory/`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the freeze row is read eventually consistent), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.375.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
