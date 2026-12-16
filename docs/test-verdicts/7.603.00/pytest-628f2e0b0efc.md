---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_last_check_radar.py::test_a_radar_review_edited_after_the_delta_stops
digest: 96d3c74cf07e6812c73eacf29f1249ed7e1bd64655c637bbf4966557c997206f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_last_check_radar.py::test_a_radar_review_edited_after_the_delta_stops
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The stop on differences is inverted, so a Radar review edited after the delta is answered ready instead of last_check_differs. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_last_check.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check.py
@@ -355,1 +355,1 @@
-        if differences:   # judged whole before any carry: a stop writes nothing
+        if not differences:  # voc-eval2 break
```

## Red

```
_______________ test_a_radar_review_edited_after_the_delta_stops _______________
<scratch>/voc-datalake/lambda/shared/test/test_migration_last_check_radar.py:65: in test_a_radar_review_edited_after_the_delta_stops
    assert (answer.get('status'), answer.get('reason')) == ('refused', 'last_check_differs')
E   AssertionError: assert ('ready', None) == ('refused', '...heck_differs')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check_radar.py::test_a_radar_review_edited_after_the_delta_stops
============================== 1 failed in 0.98s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check_radar.py::test_a_radar_review_edited_after_the_delta_stops
============================== 1 passed in 1.13s ===============================
```

```
============================== 1 passed in 1.17s ===============================
```

```
============================== 1 passed in 0.97s ===============================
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
