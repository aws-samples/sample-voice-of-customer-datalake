---
item: 7.538.00
test: voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py::TestTheKeyRow::test_a_job_whose_row_the_ttl_took_fails_by_name[deployment]
digest: 0f740543b562f398303f3a1674c0fe9f4eef5515fa40ceb59de8d8e619854313
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: b1c802826
tree: 921a6ec92b9df2cb4e2ebd4bf61b4f9d8d683d71
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A stable erasure id that a restart reuses, and the re-key secret in a row of its own that lives at most 30 days past its last use (decided 2026-12-10).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py::TestTheKeyRow::test_a_job_whose_row_the_ttl_took_fails_by_name[deployment]'
```

## Break

In `voc-datalake/lambda/jobs/retention/runs.py`, `if secret is None:; raise RekeyKeyGone('the erasure\'s re-key secret is gone')` became `if secret is None:  # voc-eval3 break; secret = _new_secret(table, key, job, ttl, now)`. In my scratch tree at train 40's freeze (37139a4a8, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/runs.py b/voc-datalake/lambda/jobs/retention/runs.py
--- a/voc-datalake/lambda/jobs/retention/runs.py
+++ b/voc-datalake/lambda/jobs/retention/runs.py
@@ -459,8 +459,8 @@
     ttl = int((now + REKEY_LIFETIME).timestamp())
     secret = _live_secret(table, key, ttl, now)
     if job.get(REKEY_TAKEN) is True:
-        if secret is None:
-            raise RekeyKeyGone('the erasure\'s re-key secret is gone')
+        if secret is None:  # voc-eval3 break
+            secret = _new_secret(table, key, job, ttl, now)
         return secret
     if secret is None:
         secret = _new_secret(table, key, job, ttl, now)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py F          [100%]
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py:112: in test_a_job_whose_row_the_ttl_took_fails_by_name
E   Failed: DID NOT RAISE RekeyKeyGone
FAILED voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py::TestTheKeyRow::test_a_job_whose_row_the_ttl_took_fails_by_name[deployment]
========================= 1 failed, 1 warning in 0.39s =========================
```

## Green

After `runs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py .          [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py .          [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py .          [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_job_whose_row_the_ttl_took_fails_by_name`: as its name says. This case: `deployment`. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as the fix it proposes: its regression tests red with its own change reverted; the key row's own unit tests, which the revert removes, each red on a break of its rule. Pre-judged GO by me on 75c05cd9f (voc-lead.md 10:4x).
- **Re-recorded** by voc-eval/248 on voc-lead's train 43 (at b1c802826) as 7.538.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
