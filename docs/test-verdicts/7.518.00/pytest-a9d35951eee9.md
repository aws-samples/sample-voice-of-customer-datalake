---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_migrate_discard_script.py::test_the_wiring_reads_the_engineering_agents_from_m1s_family_tables[with]
digest: 365454070c0d85f49857fd00846c972a8f8038c14c2261da3a36317c61ad0a2e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_discard_script.py::test_the_wiring_reads_the_engineering_agents_from_m1s_family_tables[with]'
```

## Break

In `voc-datalake/scripts/workspaces/migrate_discard.py`, `engineering_deployed=lambda: bool(deployment.family_tables.get(ENGINEERING_FAMILY_TABLE)),` became `engineering_deployed=lambda: False,  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_discard.py b/voc-datalake/scripts/workspaces/migrate_discard.py
--- a/voc-datalake/scripts/workspaces/migrate_discard.py
+++ b/voc-datalake/scripts/workspaces/migrate_discard.py
@@ -297,7 +297,7 @@
         delete_job_env=delete_job_env,
         delete_job=lambda ws: _item(workspaces, workspace_deletes.job_key(ws)),
         records=lambda ws: control_records(workspaces, ws),
-        engineering_deployed=lambda: bool(deployment.family_tables.get(ENGINEERING_FAMILY_TABLE)),
+        engineering_deployed=lambda: False,  # voc-eval3 break
         operator=lambda: m1.s0.applied_by(str(aws.client('sts').get_caller_identity()['Arn'])),
         request=request,
         record_run=lambda holder, report: m2.record_run(aggregates, holder, report, m1.checkout_version(),
```

## Red

The test file run on this break; its section, red at its own assertion:

```
__ test_the_wiring_reads_the_engineering_agents_from_m1s_family_tables[with] ___
voc-datalake/lambda/shared/test/test_migrate_discard_script.py:383: in test_the_wiring_reads_the_engineering_agents_from_m1s_family_tables
    assert script.store_for(aws, found).engineering_deployed() is deployed
E   AssertionError: assert False is True
E    +  where False = <function store_for.<locals>.<lambda> at 0xee5a418631c0>()
E    +    where <function store_for.<locals>.<lambda> at 0xee5a418631c0> = Store(default_holder=<function store_for.<locals>.<lambda> at 0xee5a4083d4e0>, meta=<function store_for.<locals>.<lamb...ion store_for.<locals>.request at 0xee5a4083d430>, record_run=<function store_for.<locals>.<lambda> at 0xee5a41863060>).engineering_deployed
E    +      where Store(default_holder=<function store_for.<locals>.<lambda> at 0xee5a4083d4e0>, meta=<function store_for.<locals>.<lamb...ion store_for.<locals>.request at 0xee5a4083d430>, record_run=<function store_for.<locals>.<lambda> at 0xee5a41863060>) = <function store_for at 0xee5a43dd6610>(namespace(resource=<function test_the_wiring_reads_the_engineering_agents_from_m1s_family_tables.<locals>.<lambda> at ...ent=<function test_the_wiring_reads_the_engineering_agents_from_m1s_family_tables.<locals>.<lambda> at 0xee5a4083d9b0>), Deployment(resources=[], tables={'workspaces': 'voc-workspaces'}, family_tables={'voc-aggregates': 'voc-aggregates', 'voc-engineering': 'voc-engineering-test'}))
E    +        where <function store_for at 0xee5a43dd6610> = <module 'migrate_discard' from '<scratch>/voc-datalake/scripts/workspaces/migrate_discard.py'>.store_for

FAILED voc-datalake/lambda/shared/test/test_migrate_discard_script.py::test_the_wiring_reads_the_engineering_agents_from_m1s_family_tables[with]
========================= 1 failed, 44 passed in 0.91s =========================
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

voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]

============================== 1 passed in 0.51s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]

============================== 1 passed in 1.12s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]

============================== 1 passed in 0.49s ===============================
```

## Reasons

`test_the_wiring_reads_the_engineering_agents_from_m1s_family_tables`: as its name says. This case: `with`. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
