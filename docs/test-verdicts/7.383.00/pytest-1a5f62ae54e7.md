---
item: 7.383.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_a_dry_run_refuses_when_default_holds_other_tokens
digest: 3966d9805b946de186a5f8d7d03a0b161b916f7f29d746436d8ce4b9adcb097d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_a_dry_run_refuses_when_default_holds_other_tokens
```

## Break

A dry run that finds other tokens in default refuses under the wrong reason: `DESIGN_TOOLS_DIFFERS` becomes `DEFAULT_TAKEN`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1482,7 +1482,7 @@
         try:
             verdict, _held = _design_tools_to_write(store, found, store.default_design_tools(found), tokens)
         except copier.FamilyDiffers:
-            return report(m1.REFUSED, reason=DESIGN_TOOLS_DIFFERS, workspace_id=found, tokens=len(tokens))
+            return report(m1.REFUSED, reason=DEFAULT_TAKEN, workspace_id=found, tokens=len(tokens))
         except _SettingsGone:
             return report(m1.REFUSED, reason=DESIGN_TOOLS_GONE, workspace_id=found, tokens=len(tokens))
         return report(m1.READY, outcome=WOULD_COPY_DESIGN_TOOLS, workspace_id=found, tokens=len(tokens),
```

## Red

```
____________ test_a_dry_run_refuses_when_default_holds_other_tokens ____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py:237: in test_a_dry_run_refuses_when_default_holds_other_tokens
    assert (report['status'], report['reason'], world.taken) == ('refused', 'design_tools_differs', [])
E   AssertionError: assert ('refused', '...lt_taken', []) == ('refused', '..._differs', [])
E     
E     At index 1 diff: 'default_taken' != 'design_tools_differs'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_a_dry_run_refuses_when_default_holds_other_tokens
============================== 1 failed in 0.59s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_a_dry_run_refuses_when_default_holds_other_tokens
============================== 1 passed in 0.76s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.71s ===============================
```

## Reasons

What it asserts: test a dry run refuses when default holds other tokens. Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migrate_copy.py`, `if there:` made `if there and False:`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.383.00, for its own evaluator (voc-eval3), at our third split of its moved entries: a later carry (voc-mp-c's wave P1 to P5) edited this test's file or its chain, which moved its digest; the earlier Break now ends the step before the test's assertion (the report has no key the test reads), so the same wall is broken here keeping the report's shape: the refusal or fault stays, under the wrong reason, code or count. The Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.383.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.383.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.383.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
