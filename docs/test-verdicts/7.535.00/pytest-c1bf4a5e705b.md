---
item: 7.535.00
test: voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_retry_keeps_the_first_tombstone_as_written
digest: c7fd9603fe87cfd30f54f931a3a7e0d2671289bde7af3fe37522f5f369ead5bf
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The feedback boards' migration follow-up (on 7.520.00): a supporter erased between M2 and M3 counts once in default, and the audience rebuild no longer refuses into…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_retry_keeps_the_first_tombstone_as_written
```

## Break

In `voc-datalake/lambda/jobs/retention/boards.py`, `aggregates.put_item(Item=dict(record), ConditionExpression='attribute_not_exists(pk)')` became `aggregates.put_item(Item=dict(record))  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/boards.py b/voc-datalake/lambda/jobs/retention/boards.py
--- a/voc-datalake/lambda/jobs/retention/boards.py
+++ b/voc-datalake/lambda/jobs/retention/boards.py
@@ -272,7 +272,7 @@
     """Put a +1's tombstone unless one is stored at its key: an earlier try or run of the same job wrote it, and it
     stays as first written (its time included)."""
     try:
-        aggregates.put_item(Item=dict(record), ConditionExpression='attribute_not_exists(pk)')
+        aggregates.put_item(Item=dict(record))  # voc-eval3 break
     except ClientError as exc:
         if not is_conditional_check_failure(exc):
             raise
```

## Red

```
______________ test_a_retry_keeps_the_first_tombstone_as_written _______________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py:208: in test_a_retry_keeps_the_first_tombstone_as_written
    assert stone['deidentified_at'] == '2026-12-10T01:00:00+00:00'
E   AssertionError: assert '2026-12-10T02:00:00+00:00' == '2026-12-10T01:00:00+00:00'
E     
E     - 2026-12-10T01:00:00+00:00
E     ?             ^
E     + 2026-12-10T02:00:00+00:00
E     ?             ^
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_retry_keeps_the_first_tombstone_as_written
============================== 1 failed in 0.38s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_retry_keeps_the_first_tombstone_as_written
============================== 1 passed in 0.36s ===============================
```

```
============================== 1 passed in 0.35s ===============================
```

```
============================== 1 passed in 0.36s ===============================
```

## Reasons

The same job's second try at one +1 finds its tombstone stored and keeps it as first written: the record's time is the first try's, never the second's (tombstones are create-only), and the +1 ends re-keyed. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
- **Re-recorded** by voc-eval3/1: Moved at train 44's freeze (3fe4e1720): train 44's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
