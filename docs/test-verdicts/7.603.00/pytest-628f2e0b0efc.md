---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_last_check_radar.py::test_a_radar_review_edited_after_the_delta_stops
digest: 782ae391306a9da465f751f06c17c8c7bf3400179a74943a8b46a7704c48c831
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_last_check_radar.py::test_a_radar_review_edited_after_the_delta_stops
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The stop on differences is inverted, so a Radar review edited after the delta is answered ready instead of last_check_differs. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_last_check.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check.py
@@ -352,1 +352,1 @@
-        if differences:   # judged whole before any carry: a stop writes nothing
+        if not differences:  # voc-eval2 break
```

## Red

```
_______________ test_a_radar_review_edited_after_the_delta_stops _______________
<scratch>/voc-datalake/lambda/shared/test/test_migration_last_check_radar.py:46: in test_a_radar_review_edited_after_the_delta_stops
    assert (answer.get('status'), answer.get('reason')) == ('refused', 'last_check_differs')
E   AssertionError: assert ('ready', None) == ('refused', '...heck_differs')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check_radar.py::test_a_radar_review_edited_after_the_delta_stops
============================== 1 failed in 0.88s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check_radar.py::test_a_radar_review_edited_after_the_delta_stops
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the stop on differences is inverted, so a Radar review edited after the delta is answered ready instead of last_check_differs.).
- **real_path**: it drives the product's own code (migration_last_check.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (answer.get('status'), answer.get('reason')) == ('refused', 'last_check_differs')
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
