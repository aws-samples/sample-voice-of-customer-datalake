---
item: 7.552.00
test: voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py::test_the_command_line_reads_the_table_and_prints_the_report
digest: 9c6b3ed01f932e492b347b9b7725bc2f09cb90b08daa5bfae4d1afae45fb9ed1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

voc-projects can expire rows on ttl, behind the core stack's -c enableProjectsTtl=true (option (a), decided on 2026-12-10); the deploy with the flag needs the owner's go

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py::test_the_command_line_reads_the_table_and_prints_the_report
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

The report calls a scan that read to the end partial and one stopped by its page cap complete.

```diff
diff --git a/voc-datalake/scripts/projects/scan_projects_ttl.py b/voc-datalake/scripts/projects/scan_projects_ttl.py
--- a/voc-datalake/scripts/projects/scan_projects_ttl.py
+++ b/voc-datalake/scripts/projects/scan_projects_ttl.py
@@ -112,7 +112,7 @@
     lines = [f'{kind}: {c["rows"]} rows, {c["passed"]} passed, {c["never_swept"]} never swept'
              for kind, c in counts.items()]
     total = sum(c['rows'] for c in counts.values())
-    lines.append(f'total: {total} rows with a ttl' + (' (partial: --max-pages reached)' if partial else ''))
+    lines.append(f'total: {total} rows with a ttl' + (' (partial: --max-pages reached)' if not partial else ''))
     return '\n'.join(lines)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py F       [100%]
voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py:117: in test_the_command_line_reads_the_table_and_prints_the_report
E   AssertionError: assert 'total: 8 row...ages reached)' == 'total: 8 rows with a ttl'
E     
E     - total: 8 rows with a ttl
E     + total: 8 rows with a ttl (partial: --max-pages reached)
FAILED voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py::test_the_command_line_reads_the_table_and_prints_the_report
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `scan_projects_ttl.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py .       [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py .       [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py .       [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

## Reasons

- **Tests the item.** The command line reads the table and prints the report.
- **Real path.** The real scan (scripts/projects/scan_projects_ttl.py) and M3-4's route and M4's undo (scripts/workspaces/migration_routes.py, migration_unroute.py) against moto's tables, or the scan's command line as an operator runs it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the report calls a scan that read to the end partial and one stopped by its page cap complete), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.552.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
