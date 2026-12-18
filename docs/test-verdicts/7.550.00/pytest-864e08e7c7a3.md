---
item: 7.550.00
test: voc-datalake/lambda/api/test/test_erasure_stable_id_case.py::test_a_restart_with_other_capitals_keeps_the_id[capitals failed, lower asked]
digest: 9e69f0425835046edb58b03bbf2dad5168cb23f90ae4990f2db9456373c199b7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

7.548.00's two follow-ups (its review's).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_erasure_stable_id_case.py::test_a_restart_with_other_capitals_keeps_the_id[capitals failed, lower asked]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 46's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0dcb4720d.

## Break

A restart's hash of an email no longer lower-cases it, so other capitals start a new erasure.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2891,7 +2891,7 @@
     """(7.550.00) The value's hash as a restart's lookup compares it: an email's lower-cased, the spelling the erasure
     matches beside the value as typed (shared/retention.py ``erase_filter``: ``strip().lower()``; never ``casefold``,
     which would make one erasure of addresses ``lower`` keeps apart, ß and ss among them); any other value's as typed."""
-    return sha256_hex(value.lower() if field == 'email' else value)
+    return sha256_hex(value)  # voc-eval break
 
 
 def _continued_erasure(request: ErasureRequest, context: WorkspaceContext | None) -> str | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id_case.py F            [100%]
voc-datalake/lambda/api/test/test_erasure_stable_id_case.py:45: in test_a_restart_with_other_capitals_keeps_the_id
E   AssertionError: assert 'er_01a28905fc55' == 'er_01a28905fc4d'
E     
E     - er_01a28905fc4d
E     ?              ^^
E     + er_01a28905fc55
E     ?              ^^
FAILED voc-datalake/lambda/api/test/test_erasure_stable_id_case.py::test_a_restart_with_other_capitals_keeps_the_id[capitals failed, lower asked]
========================= 1 failed, 1 warning in 0.69s =========================
```

## Green

After `settings_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id_case.py .            [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id_case.py .            [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id_case.py .            [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

## Reasons

- **Tests the item.** A restart with other capitals keeps the id.
- **Real path.** The real erasure start (lambda/api/settings_handler.py, `_restart_hash` and `_continued_erasure`) through POST /settings/erasure as API Gateway calls it, the job rows on moto; nothing of the rule under test mocked.
- **Not a tautology.** The test compares two job rows' ids that the route returned: a new job id, but the first erasure's id carried. Neither is a value the test or the code shares by construction.
- **Fails on the break.** With the break (a restart's hash of an email no longer lower-cases it, so other capitals start a new erasure), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 46 as 7.550.00 (at 0dcb4720d, tree ece03951), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.550.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.550.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
