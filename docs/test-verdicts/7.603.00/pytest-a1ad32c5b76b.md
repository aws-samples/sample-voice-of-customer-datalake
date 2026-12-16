---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_the_comparison_hands_the_rollback_the_opt_outs_its_rows_part_names
digest: 70c29d26047030654279c8d6d5b5c53862bacbed3d523fe3c74a6468c4ded44c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_the_comparison_hands_the_rollback_the_opt_outs_its_rows_part_names
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

compare's ready answer drops the rows part's unsubscribed_back list, so the rollback is handed nobody to write back. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_rollback_compare.py
+++ b/voc-datalake/scripts/workspaces/migration_rollback_compare.py
@@ -382,1 +382,1 @@
-for note in (*NOTES, UNSUBSCRIBED_BACK) if note in answer})
+for note in NOTES if note in answer}) # voc-eval2 break
```

## Red

```
___ test_the_comparison_hands_the_rollback_the_opt_outs_its_rows_part_names ____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py:152: in test_the_comparison_hands_the_rollback_the_opt_outs_its_rows_part_names
    assert (answer.get('status'), answer.get('unsubscribed_back')) == ('ready', named)
E   AssertionError: assert ('ready', None) == ('ready', [{'...': 'a', ...}])
E     
E     At index 1 diff: None != [{'table': 'voc-participants', 'pk': 'PERSON#per_1', 'sk': 'META', 'unsubscribed_at': 'a', 'updated_at': 'a'}]
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_the_comparison_hands_the_rollback_the_opt_outs_its_rows_part_names
============================== 1 failed in 0.98s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_the_comparison_hands_the_rollback_the_opt_outs_its_rows_part_names
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 0.91s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (compare's ready answer drops the rows part's unsubscribed_back list, so the rollback is handed nobody to write back.).
- **real_path**: it drives the product's own code (migration_rollback_compare.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (answer.get('status'), answer.get('unsubscribed_back')) == ('ready', named)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
