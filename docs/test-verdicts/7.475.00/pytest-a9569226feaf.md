---
item: 7.475.00
test: voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_feedback_form_job_deletes_its_own_test_rows_only
digest: 84130102f20710710bd3f8f8d6d7d6ae11bf7d4aa3cd3a9a836257c3349cea45
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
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

Default's own whole-source erasure: a route past the move for erasing one of default's sources.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_feedback_form_job_deletes_its_own_test_rows_only
```

## Break

In `voc-datalake/lambda/jobs/retention/form_tests.py`, `return (lambda _row: True) if source == FEEDBACK_FORM_SOURCE else None` became `return None  # voc-eval3 break`. In my scratch tree at train 30's frozen sha (5a86bab0d) with the landing fix staged (tree ad970e4a, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
--- a/voc-datalake/lambda/jobs/retention/form_tests.py
+++ b/voc-datalake/lambda/jobs/retention/form_tests.py
@@ -131,1 +131,1 @@
-        return (lambda _row: True) if source == FEEDBACK_FORM_SOURCE else None
+        return None  # voc-eval2 refit
```

## Red

```
________ test_defaults_feedback_form_job_deletes_its_own_test_rows_only ________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py:244: in test_defaults_feedback_form_job_deletes_its_own_test_rows_only
    assert (_left(aws, DEFAULT), _left(aws, WS_TWO), _left(aws)) == (set(), {f'r-{WS_TWO}'}, {'r-None'})
E   AssertionError: assert ({'r-ws_01JC3...}, {'r-None'}) == (set(), {'r-w...}, {'r-None'})
E     
E     At index 0 diff: {'r-ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'} != set()
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_feedback_form_job_deletes_its_own_test_rows_only
============================== 1 failed in 1.18s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_feedback_form_job_deletes_its_own_test_rows_only
============================== 1 passed in 1.17s ===============================
```

```
============================== 1 passed in 1.15s ===============================
```

```
============================== 1 passed in 1.10s ===============================
```

## Reasons

`test_defaults_feedback_form_job_deletes_its_own_test_rows_only`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over a91965544 (voc-eval3's 18:4x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 31's frozen sha (698db5706) with voc-lead's landing fixes staged (tree 25b4f4f7): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 8df117e84 as 7.475.00, taken for voc-eval3/1 (voc-lead's 02:01 and the 02:05 split, which gave voc-eval2 train 57's moved entries outside lambda/shared/test/): a later carry edited this test's file or its chain, which moved its digest.
- **Refitted** by voc-eval2/1 at 2038bc33e: the Break above is the earlier one's rule on the code as 7.615.00 left it (the line as it reads now; only its context changed); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
