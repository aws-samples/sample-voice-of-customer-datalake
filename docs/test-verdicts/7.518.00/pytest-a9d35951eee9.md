---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_migrate_discard_script.py::test_the_wiring_reads_the_engineering_agents_from_m1s_family_tables[with]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_discard_script.py::test_the_wiring_reads_the_engineering_agents_from_m1s_family_tables[with]'
```

## Break

In `voc-datalake/scripts/workspaces/migrate_discard.py`, `engineering_deployed=lambda: bool(deployment.family_tables.get(ENGINEERING_FAMILY_TABLE)),` became `engineering_deployed=lambda: False,  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_discard.py b/voc-datalake/scripts/workspaces/migrate_discard.py
--- a/voc-datalake/scripts/workspaces/migrate_discard.py
+++ b/voc-datalake/scripts/workspaces/migrate_discard.py
@@ -320,7 +320,7 @@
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

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_discard_script.py:434: in test_the_wiring_reads_the_engineering_agents_from_m1s_family_tables
E   AssertionError: assert False is True
E    +  where False = <function store_for.<locals>.<lambda> at 0xf88d429da560>()
E    +    where <function store_for.<locals>.<lambda> at 0xf88d429da560> = Store(default_holder=<function store_for.<locals>.<lambda> at 0xf88d429da090>, meta=<function store_for.<locals>.<lamb...ion store_for.<locals>.request at 0xf88d429d9fe0>, record_run=<function store_for.<locals>.<lambda> at 0xf88d429da6c0>).engineering_deployed
E    +      where Store(default_holder=<function store_for.<locals>.<lambda> at 0xf88d429da090>, meta=<function store_for.<locals>.<lamb...ion store_for.<locals>.request at 0xf88d429d9fe0>, record_run=<function store_for.<locals>.<lambda> at 0xf88d429da6c0>) = <function store_for at 0xf88d43775170>(namespace(resource=<function test_the_wiring_reads_the_engineering_agents_from_m1s_family_tables.<lo
E    +        where <function store_for at 0xf88d43775170> = <module 'migrate_discard' from '<scratch>/voc-datalake/scripts/workspaces/migrate_discard.py'>.store_for
FAILED voc-datalake/lambda/shared/test/test_migrate_discard_script.py::test_the_wiring_reads_the_engineering_agents_from_m1s_family_tables[with]
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `migrate_discard.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_the_wiring_reads_the_engineering_agents_from_m1s_family_tables`: as its name says. This case: `with`. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.518.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
