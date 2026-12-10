---
item: 7.538.00
test: voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py::TestTheKeyRow::test_a_restart_takes_the_failed_jobs_secret_and_keys_alike[workspace]
digest: e8704ce6a5b8b4e89d6dcd5e24f355b0e71e65d209b2a315c8744d9a03bb6298
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
sha: 37139a4a83e6eec2ff176910fd5bbbbb97d55724
tree: 0531b4c53ac919973ba925cff6e893fb645e8f95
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

The test file run on this break; its section, red at its own assertion:

```
_ TestTheKeyRow.test_a_restart_takes_the_failed_jobs_secret_and_keys_alike[workspace] _
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py:104: in test_a_restart_takes_the_failed_jobs_secret_and_keys_alike
    assert restart == first
E   AssertionError: assert 'ca21f9722d86...42a8edb4532d0' == '7a6f81171fd8...b4c1dff5b44b6'
E     
E     - 7a6f81171fd8cf217db2fce777468ec60da94e94dd497b74da5b4c1dff5b44b6
E     + ca21f9722d866a07cbe094283a4fb5d66de1560d4d8b9b89cfd42a8edb4532d0

FAILED voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py::TestTheKeyRow::test_a_restart_takes_the_failed_jobs_secret_and_keys_alike[workspace]
========================= 6 failed, 14 passed in 3.12s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py .          [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py .          [100%]

============================== 1 passed in 0.45s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py .          [100%]

============================== 1 passed in 0.45s ===============================
```

## Reasons

`test_a_restart_takes_the_failed_jobs_secret_and_keys_alike`: as its name says. This case: `workspace`. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as the fix it proposes: its regression tests red with its own change reverted; the key row's own unit tests, which the revert removes, each red on a break of its rule. Pre-judged GO by me on 75c05cd9f (voc-lead.md 10:4x).
