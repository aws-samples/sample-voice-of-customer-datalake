---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_run_apply_with_the_gaps_acknowledgement_goes_on_to_m1s_dry_run
digest: 11d1adbbf2c6293b10c044a50f0ecc5900a4da55b09f9f861f0198ed36875b5b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_run_apply_with_the_gaps_acknowledgement_goes_on_to_m1s_dry_run
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The acknowledgement check is inverted: run --apply with --accept-erasure-panel-gap is refused erasure_panel_gap_unaccepted and never reaches M1's dry run. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1414,1 +1414,1 @@
-    if options.step == RUN and options.apply and not options.accept_erasure_panel_gap:
+    if options.step == RUN and options.apply and options.accept_erasure_panel_gap:  # voc-eval2 break
```

## Red

```
_____ test_run_apply_with_the_gaps_acknowledgement_goes_on_to_m1s_dry_run ______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py:237: in test_run_apply_with_the_gaps_acknowledgement_goes_on_to_m1s_dry_run
    assert report.get('reason') != 'erasure_panel_gap_unaccepted'
E   AssertionError: assert 'erasure_panel_gap_unaccepted' != 'erasure_panel_gap_unaccepted'
E    +  where 'erasure_panel_gap_unaccepted' = <built-in method get of dict object at 0xee8654e20f80>('reason')
E    +    where <built-in method get of dict object at 0xee8654e20f80> = {'status': 'refused', 'step': 'run', 'applied': True, 'checked_at': '2026-12-15T12:00:00.483998+00:00', ...}.get
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_run_apply_with_the_gaps_acknowledgement_goes_on_to_m1s_dry_run
============================== 1 failed in 0.59s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_run_apply_with_the_gaps_acknowledgement_goes_on_to_m1s_dry_run
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.60s ===============================
```

```
============================== 1 passed in 0.60s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the acknowledgement check is inverted: run --apply with --accept-erasure-panel-gap is refused erasure_panel_gap_unaccepted and never reaches M1's dry run.).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert report.get('reason') != 'erasure_panel_gap_unaccepted'  (in the test function)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
