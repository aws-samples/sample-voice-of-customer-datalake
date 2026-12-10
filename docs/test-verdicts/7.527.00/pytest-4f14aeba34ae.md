---
item: 7.527.00
test: voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheApply::test_an_apply_whose_outcome_is_unknown_is_said_uncertain_and_recorded[error0]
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

3h-M4: the discard's follow-up, the owner's decisions of 2026-12-09 (1 to 3) and its carry's nits.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheApply::test_an_apply_whose_outcome_is_unknown_is_said_uncertain_and_recorded[error0]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

An apply whose outcome is unknown is said failed instead of uncertain.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_discard.py b/voc-datalake/scripts/workspaces/migrate_discard.py
--- a/voc-datalake/scripts/workspaces/migrate_discard.py
+++ b/voc-datalake/scripts/workspaces/migrate_discard.py
@@ -252,7 +252,7 @@
         return report(m1.REFUSED, reason=REQUEST_REFUSED, detail=str(error), workspace_id=ws, **record)
     except (ClientError, BotoCoreError) as error:
         # An AWS error the request could not settle: it may have committed (D4: recorded, never a refusal).
-        done = report(m1.ERROR, outcome=DISCARD_OUTCOME_UNKNOWN, error_code=m1.s0.error_code(error),
+        done = report(m1.ERROR, outcome='failed', error_code=m1.s0.error_code(error),
                       detail=OUTCOME_UNKNOWN_DETAIL.format(ws=ws), workspace_id=ws, **record)
     else:
         done = report(m1.READY, outcome=DISCARD_REQUESTED, workspace_id=ws, job_status=job.get('status'), **record)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_discard_script.py:321: in test_an_apply_whose_outcome_is_unknown_is_said_uncertain_and_recorded
E   AssertionError: assert ('error', 'failed') == ('error', 'di...come_unknown')
E     
E     At index 1 diff: 'failed' != 'discard_outcome_unknown'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheApply::test_an_apply_whose_outcome_is_unknown_is_said_uncertain_and_recorded[error0]
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `migrate_discard.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An apply whose outcome is unknown is said uncertain and recorded.
- **Real path.** The real M4 code the test names (the workspace delete job and its sweeps, the discard script, the reviewed run and the ops alarms), driven as its callers drive it, the AWS calls against moto where it makes any; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (an apply whose outcome is unknown is said failed instead of uncertain), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.527.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
