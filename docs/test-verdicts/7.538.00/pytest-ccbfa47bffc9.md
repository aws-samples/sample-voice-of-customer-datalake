---
item: 7.538.00
test: voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py::TestTheKeyRow::test_a_job_whose_row_the_ttl_took_fails_by_name[deployment]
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

The test file run on this break; its section, red at its own assertion:

```
__ TestTheKeyRow.test_a_job_whose_row_the_ttl_took_fails_by_name[deployment] ___
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py:112: in test_a_job_whose_row_the_ttl_took_fails_by_name
    with pytest.raises(runs.RekeyKeyGone):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE RekeyKeyGone

FAILED voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py::TestTheKeyRow::test_a_job_whose_row_the_ttl_took_fails_by_name[deployment]
========================= 5 failed, 15 passed in 2.98s =========================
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

============================== 1 passed in 0.43s ===============================
```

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

## Reasons

`test_a_job_whose_row_the_ttl_took_fails_by_name`: as its name says. This case: `deployment`. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as the fix it proposes: its regression tests red with its own change reverted; the key row's own unit tests, which the revert removes, each red on a break of its rule. Pre-judged GO by me on 75c05cd9f (voc-lead.md 10:4x).
