---
item: 7.383.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_a_dry_run_says_nothing_would_be_written_when_default_holds_the_same
digest: 04f4b66f23da422b81bdb36408b15ba655b5822f61abb76abc039c277ca331a0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2, the plugins and design-tools steps held at their edges (the review notes of 7.366.00 and 7.367.00): neither writes into a default that was opened or deleted after its opening checks, an AWS fa…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_a_dry_run_says_nothing_would_be_written_when_default_holds_the_same
```

## Break

In `scripts/workspaces/migrate_copy.py`, `would_write=would_write)` made `would_write=True or would_write)`. In my scratch tree at train 13's frozen sha (93eddc019, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -783,7 +783,7 @@
         except copier.FamilyDiffers:
             return report(m1.REFUSED, reason=DESIGN_TOOLS_DIFFERS, workspace_id=found, tokens=len(tokens))
         return report(m1.READY, outcome=WOULD_COPY_DESIGN_TOOLS, workspace_id=found, tokens=len(tokens),
-                      would_write=would_write)
+                      would_write=True or would_write)
     return _recorded(store, holder, report, lambda: _copy_design_tools(store, found, tokens, holder, report, now))
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py:244: in test_a_dry_run_says_nothing_would_be_written_when_default_holds_the_same
E   AssertionError: assert ('would_copy_..._tools', True) == ('would_copy_...tools', False)
E     
E     At index 1 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_a_dry_run_says_nothing_would_be_written_when_default_holds_the_same
========================= 1 failed, 1 warning in 0.43s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py .       [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py .       [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py .       [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

What it asserts: test a dry run says nothing would be written when default holds the same. Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migrate_copy.py`, `would_write=would_write)` made `would_write=True or would_write)`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.383.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
