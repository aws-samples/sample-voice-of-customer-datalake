---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_the_report_keeps_only_the_openings_codes
digest: 17de525d3905090f41fe5a2a8297d0aa8be432d46f8f564525564da50d16f1a1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, M3-4 part 2: the mark's writer (docs/multi-workspace.md, "The cut-over mark", step 4).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_the_report_keeps_only_the_openings_codes
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `return {name: value for name, value in kept.items() if value is not None}` became `return {**answer, **{name: value for name, value in kept.items() if value is not None}}  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -778,7 +778,7 @@
             and not isinstance(answer.get('reread_seconds'), bool) else None,
             'reread_carried': answer.get('reread_carried') if isinstance(answer.get('reread_carried'), int)
             and not isinstance(answer.get('reread_carried'), bool) else None}
-    return {name: value for name, value in kept.items() if value is not None}
+    return {**answer, **{name: value for name, value in kept.items() if value is not None}}  # voc-eval3 break
 
 
 def mark_held(store: Store, report: m2.Reporter, holder: str, shown: Mapping[str, Any], summary: Mapping[str, Any],
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py:182: in test_the_report_keeps_only_the_openings_codes
E   AssertionError: assert {'status': 's...carried', ...} == {'status': 's...ifted': False}
E     
E     Omitting 4 identical items, use -vv to show
E     Left contains 2 more items:
E     {'detail': 'a message the opening carried', 'rows': [{'pk': 'WS#x'}]}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_the_report_keeps_only_the_openings_codes
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

## Reasons

`test_the_report_keeps_only_the_openings_codes`: as its name says. Real path: M3's own run (scripts/workspaces/migrate_cutover.py ``run_step``, ``mark_held``, ``lifted``) over the test's recording store and its stand-in verify and opening (seams the run takes); the rule under test is the script's own code, none of it mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 34 (at 740b2ee67) as 7.476.00, for its own evaluator, as voc-lead's 09:46 split of train 34 gives 7.496.00's re-judged files to voc-eval: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.476.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.476.00: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_migrate_cutover_mark.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.476.00, on voc-lead's 23:10 ask: its record's judged `deployment_freeze.py` matched no commit's content, so it is judged again on the file as it is. The Break is the earlier verdict's own, applied in a scratch tree equal to 724b6aa1f with voc-lead's landing fix copied in (the `tree` above is voc-mp-work's staged tree), every file under test checked equal to voc-mp-work's. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change, with only the context that places it once in today's file (the lines around it moved); the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at a6d0f373d, tree a760b4aa): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
