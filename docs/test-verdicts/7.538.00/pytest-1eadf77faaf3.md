---
item: 7.538.00
test: voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py::TestTheKeyRow::test_a_restart_takes_the_failed_jobs_secret_and_keys_alike[workspace]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py::TestTheKeyRow::test_a_restart_takes_the_failed_jobs_secret_and_keys_alike[workspace]'
```

## Break

In `voc-datalake/lambda/jobs/retention/runs.py`, `key = _rekey_row(erasure_of(job), scope)` became `key = _rekey_row(str(job.get('job_id') or job['sk']), scope)  # voc-eval3 break`. In my scratch tree at train 40's freeze (37139a4a8, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/runs.py b/voc-datalake/lambda/jobs/retention/runs.py
--- a/voc-datalake/lambda/jobs/retention/runs.py
+++ b/voc-datalake/lambda/jobs/retention/runs.py
@@ -455,7 +455,7 @@
     one its failed job left; then the job row says it took one. A job that took one and finds the row gone fails
     (``RekeyKeyGone``)."""
     table = table_view(scope, aggregates_table)
-    key = _rekey_row(erasure_of(job), scope)
+    key = _rekey_row(str(job.get('job_id') or job['sk']), scope)  # voc-eval3 break
     ttl = int((now + REKEY_LIFETIME).timestamp())
     secret = _live_secret(table, key, ttl, now)
     if job.get(REKEY_TAKEN) is True:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py F          [100%]
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py:104: in test_a_restart_takes_the_failed_jobs_secret_and_keys_alike
E   AssertionError: assert '77df75ccb8bc...6f642bc843bad' == '8aef0e2af9bc...0b6fbf609cf51'
E     
E     - 8aef0e2af9bcf11fbf22c4361d1b05c199ee2429d4033158f8d0b6fbf609cf51
E     + 77df75ccb8bc86936b2581a7336903979d6a99455ac31dcaefb6f642bc843bad
FAILED voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py::TestTheKeyRow::test_a_restart_takes_the_failed_jobs_secret_and_keys_alike[workspace]
========================= 1 failed, 1 warning in 0.40s =========================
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
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py .          [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_restart_takes_the_failed_jobs_secret_and_keys_alike`: as its name says. This case: `workspace`. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as the fix it proposes: its regression tests red with its own change reverted; the key row's own unit tests, which the revert removes, each red on a break of its rule. Pre-judged GO by me on 75c05cd9f (voc-lead.md 10:4x).
- **Re-recorded** by voc-eval/248 on voc-lead's train 43 (at b1c802826) as 7.538.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
