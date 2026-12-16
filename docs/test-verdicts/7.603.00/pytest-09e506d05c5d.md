---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_resume_apply_reaches_its_own_checks
digest: 2909e3fa4e745366d6140291493ac11af823127fd8d31e92c2403fc54490a758
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: f2bcc5d58
tree: a3204a8a3c9d94e093da64173607d95932edfc45
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_resume_apply_reaches_its_own_checks
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The command line's before-any-read refusal of an apply without --hold is widened to resume --apply, so resume --apply is refused again (run_apply_needs_hold) and never reaches its own not_marked check. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1404,1 +1404,1 @@
-    if options.step == RUN and options.apply and not options.hold:
+    if options.step in (RUN, RESUME) and options.apply and not options.hold:  # voc-eval2 break
```

## Red

```
___________________ test_resume_apply_reaches_its_own_checks ___________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py:189: in test_resume_apply_reaches_its_own_checks
    assert (report.get('status'), report.get('reason'), report.get('step')) == ('refused', 'not_marked', 'resume')
E   AssertionError: assert ('refused', '..._hold', 'run') == ('refused', '...ed', 'resume')
E     
E     At index 1 diff: 'run_apply_needs_hold' != 'not_marked'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_resume_apply_reaches_its_own_checks
============================== 1 failed in 0.44s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_resume_apply_reaches_its_own_checks
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the command line's before-any-read refusal of an apply without --hold is widened to resume --apply, so resume --apply is refused again (run_apply_needs_hold) and never reaches its own not_marked check.).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (report.get('status'), report.get('reason'), report.get('step')) == ('refused', 'not_marked', 'resume')  (in the test function)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a3204a8a at f2bcc5d58 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
