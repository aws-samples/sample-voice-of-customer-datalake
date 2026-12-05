---
item: 7.318.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_precondition_0s_stream_check_is_judged_from_the_checkouts_rule
digest: 66447bde118a3ca3b87f757e2da8a718bc4f1021f3a85d570de73de5ee865331
verdict: ACCEPT
evaluator: voc-eval/231
author: voc-mp-d/author
sha: 3a35cad73
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2a of the migration into default: the stream consumers skip the migration's own writes. An insert or modify whose new image carries the migration's marker and whose old image does not is the migration's own; an application's whole-item put, an edit leaving the marker as it was and every removal never are. The aggregator, the one stream consumer, skips such a record on its one-record path before the scope's status read (counted, no counter or data version moved) and never lets one join a coalesced run; the dry run's precondition 0 imports the rule from the checkout and runs it on stand-in records.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_precondition_0s_stream_check_is_judged_from_the_checkouts_rule
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 6c53138ce, the carry's HEAD.

## Break

In `migrate_default.py` line 323, one condition changed: `return Check(0, 'stream_consumers_skip', False, 'not judged: the checkout is not the relea` becomes `return Check(0, 'stream_consumers_skip', True, 'not judged: the checkout is not the releas`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -323,7 +323,7 @@
     never. A property of the code: not judged when the checkout is not the release; a module that cannot be imported
     is a setup error, never a pass."""
     if not judged:
-        return Check(0, 'stream_consumers_skip', False, 'not judged: the checkout is not the release')
+        return Check(0, 'stream_consumers_skip', True, 'not judged: the checkout is not the release')
     try:
         from shared import migration_writes
     except Exception as error:  # any failure to import is a refusal to judge, named
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:690: in test_precondition_0s_stream_check_is_judged_from_the_checkouts_rule
E   AssertionError: assert Check(precond... the release') == Check(precond... the release')
E     
E     Omitting 3 identical items, use -vv to show
E     Differing attributes:
E     ['passed']
E     
E     Drill down into differing attribute passed:
E       passed: True != False
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_precondition_0s_stream_check_is_judged_from_the_checkouts_rule
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Precondition 0s stream check is judged from the checkouts rule.
- **Real path.** The real rule (`shared/migration_writes.py`), the aggregator (`lambda/aggregator/handler.py`) over moto tables with the dedupe table, and the dry run (`scripts/workspaces/migrate_default.py`) over the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_default.py` line 323, one condition changed: `return Check(0, 'stream_consumers_skip', False, 'not judged: the checkout is not the relea` becomes `return Check(0, 'stream_consumers_skip', True, 'not judged: the checkout is not the releas`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/230 on voc-lead's carry of voc-mp-d's M2a as 7.318.00 (at 6c53138ce, tree fefada38), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
