---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_last_check_that_stops_names_its_part
digest: 14dc8210b8f64c3d6d115fda189d400e697711e37dc66882abff493c6e96353c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_last_check_that_stops_names_its_part
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The part is kept only for a counters stop, so a last check that stops is not named by its part. (Refitted on the carried tree: Only the trailing comment changed (7.619.00 -> 7.603.00); the pre-judge broke the same rule before the line moved.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -161,1 +161,1 @@
-    part = answer.get('last_check_step') if reason == LAST_CHECK_REFUSED else None   # 7.603.00: the last check's
+    part = answer.get('last_check_step') if reason == COUNTERS_REFUSED else None  # voc-eval2 break
```

## Red

```
_________________ test_a_last_check_that_stops_names_its_part __________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py:207: in test_a_last_check_that_stops_names_its_part
    assert ({name: answer.get(name) for name in ('reason', 'step_reason', 'step_part')}
E   AssertionError: assert {'reason': 'l...p_part': None} == {'reason': 'l...rt': 'tokens'}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'step_part': None} != {'step_part': 'tokens'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_last_check_that_stops_names_its_part
============================== 1 failed in 0.52s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_last_check_that_stops_names_its_part
============================== 1 passed in 0.50s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the part is kept only for a counters stop, so a last check that stops is not named by its part. (Refitted on the carried tree: Only the trailing comment changed (7.619.00 -> 7.603.00); the pre-judge broke the same rule before the line moved.)).
- **real_path**: it drives the product's own code (migrate_opening.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert {name: answer.get(name) for name in ('reason', 'step_reason', 'step_part')} == {..., 'step_part': 'tokens'} fails: step_part None
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
