---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheApply::test_the_slug_must_be_typed_exactly[Default]
digest: 61f67f514e718d2f5a2deda726d11c0a81c50f590975065a9cc84d618c00e7bc
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4, the discard, slice 1 (docs/multi-workspace.md, "Rollback, the 30 days, the cleanup and the discard"): an operator abandons the migration's copy before any cut-over, reviewed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheApply::test_the_slug_must_be_typed_exactly[Default]'
```

## Break

The confirm slug is matched case-insensitively by the slug check, so a slug typed in another case gets past it and is refused only as a review refusal, not slug_not_confirmed.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_discard.py b/voc-datalake/scripts/workspaces/migrate_discard.py
--- a/voc-datalake/scripts/workspaces/migrate_discard.py
+++ b/voc-datalake/scripts/workspaces/migrate_discard.py
@@ -234,8 +234,10 @@
                                             reviewed_sha256=review.report_sha256)
     except reviewed_run.ApplyRefused as error:
         return report(m1.REFUSED, reason=REVIEW_REFUSED, detail=str(error), workspace_id=ws)
+    if (review.confirm_slug or '').casefold() != DEFAULT_WORKSPACE_SLUG:  # voc-eval break
+        return report(m1.REFUSED, reason=SLUG_NOT_CONFIRMED, workspace_id=ws)
     if review.confirm_slug != DEFAULT_WORKSPACE_SLUG:
-        return report(m1.REFUSED, reason=SLUG_NOT_CONFIRMED, workspace_id=ws)
+        return report(m1.REFUSED, reason=REVIEW_REFUSED, workspace_id=ws)
     reason, ws = refusal(store)
     if reason is not None or ws is None:
         return _refused(report, store, reason, ws)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_discard_script.py:295: in test_the_slug_must_be_typed_exactly
E   AssertionError: assert ('review_refused', 0) == ('slug_not_confirmed', 0)
E     
E     At index 0 diff: 'review_refused' != 'slug_not_confirmed'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheApply::test_the_slug_must_be_typed_exactly[Default]
========================= 1 failed, 1 warning in 0.55s =========================
```

## Green

After `migrate_discard.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_the_slug_must_be_typed_exactly`: as its name says. This case: `Default`. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.518.00, for its own evaluator, voc-eval3, whose session was not running: a later carry edited this test's file or its chain, which moved its digest, and the earlier verdict's Break no longer ends the test at its own assertion (red, but not at an assertion). The Break is that rule broken at its current place so that it does; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
