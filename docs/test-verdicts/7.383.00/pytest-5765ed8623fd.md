---
item: 7.383.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_design_tools_with_no_default_refuses_and_writes_nothing
digest: 8c03b23bc7237c88f5c77717f5244ab5bf959bbf20e8c7a7f20f00deb1074918
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_design_tools_with_no_default_refuses_and_writes_nothing
```

## Break

design-tools with no default refuses under the wrong reason: `NO_DEFAULT` becomes `DEFAULT_TAKEN`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -710,7 +710,7 @@
     default, or another holder's), then M1's dry run, whose refusal stops the step too."""
     found, ours = own_default(store)
     if found is None:
-        return report(m1.REFUSED, reason=NO_DEFAULT)
+        return report(m1.REFUSED, reason=DEFAULT_TAKEN)
     if not ours:
         return report(m1.REFUSED, reason=DEFAULT_TAKEN, workspace_id=found)
     refused = report.dry_run(dry_run)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py:78: in test_design_tools_with_no_default_refuses_and_writes_nothing
E   AssertionError: assert ('default_taken', [], []) == ('no_default', [], [])
E     
E     At index 0 diff: 'default_taken' != 'no_default'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_design_tools_with_no_default_refuses_and_writes_nothing
========================= 1 failed, 1 warning in 0.49s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py .       [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py .       [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py .       [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

What it asserts: test design tools with no default refuses and writes nothing. Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migrate_copy.py`, `if found is None:` made `if found is None and False:`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.383.00, for its own evaluator (voc-eval3), at our third split of its moved entries: a later carry (voc-mp-c's wave P1 to P5) edited this test's file or its chain, which moved its digest; the earlier Break now ends the step before the test's assertion (the report has no key the test reads), so the same wall is broken here keeping the report's shape: the refusal or fault stays, under the wrong reason, code or count. The Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.383.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.383.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.383.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
