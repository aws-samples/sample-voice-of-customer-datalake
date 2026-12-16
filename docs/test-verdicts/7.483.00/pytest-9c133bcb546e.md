---
item: 7.483.00
test: voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_an_erasure_by_email_meeting_it_ends_failed_too
digest: 5bc412bc09beea0e0178611c300cce97d0c0e1b33280fdf0290169a12b94a970
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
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

3h-M3, the cut-over: under the freeze, a mark naming another workspace than the slug guard's default stops a deployment erasure, named, instead of letting it miss default's copies (7.505.00's review…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_an_erasure_by_email_meeting_it_ends_failed_too
```

## Break

In `voc-datalake/lambda/shared/platform_workspaces.py`, `if marked is not None and marked != default:` became `if False:  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -263,7 +263,7 @@
     ``migrating_default`` and the retention worker's reverse reach (jobs/retention/handler.py ``_as_the_deployment``).
     One strongly consistent GetItem; a failed read raises."""
     marked = mark_names(table)
-    if marked is not None and marked != default:
+    if False:  # voc-eval3 break
         raise MalformedMark('the mark names no default the slug guard holds')
     return marked == default
 
```

## Red

```
_____________ test_an_erasure_by_email_meeting_it_ends_failed_too ______________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py:91: in test_an_erasure_by_email_meeting_it_ends_failed_too
    assert result['status'] == 'failed'
E   AssertionError: assert 'completed' == 'failed'
E     
E     - failed
E     + completed
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_an_erasure_by_email_meeting_it_ends_failed_too
============================== 1 failed in 0.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_an_erasure_by_email_meeting_it_ends_failed_too
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

## Reasons

`test_an_erasure_by_email_meeting_it_ends_failed_too`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
