---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_a_row_the_rules_refuse_stops_by_the_rollbacks_own_name
digest: 3127018da027ecc75505615e16789f488f8d40660be771a9b60c454fa7ee7fb9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_a_row_the_rules_refuse_stops_by_the_rollbacks_own_name
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A row the copy's rules refuse is named by step 7's last_check_row_refused instead of the rollback's own rollback_row_refused. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_rollback_compare.py
+++ b/voc-datalake/scripts/workspaces/migration_rollback_compare.py
@@ -91,1 +91,1 @@
-ROLLBACK_ROW_REFUSED: Final = 'rollback_row_refused'
+ROLLBACK_ROW_REFUSED: Final = 'last_check_row_refused' # voc-eval2 break
```

## Red

```
_________ test_a_row_the_rules_refuse_stops_by_the_rollbacks_own_name __________
<scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_rows.py:210: in test_a_row_the_rules_refuse_stops_by_the_rollbacks_own_name
    assert answered(lambda: _rows(rollback, world), rollback.m2.REFUSALS, 'a refused row') == {
E   AssertionError: assert {'status': 'r...cipants', ...} == {'status': 'r...cipants', ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'reason': 'last_check_row_refused'} != {'reason': 'rollback_row_refused'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_a_row_the_rules_refuse_stops_by_the_rollbacks_own_name
============================== 1 failed in 0.86s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_a_row_the_rules_refuse_stops_by_the_rollbacks_own_name
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a row the copy's rules refuse is named by step 7's last_check_row_refused instead of the rollback's own rollback_row_refused.).
- **real_path**: it drives the product's own code (migration_rollback_compare.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert answered(lambda: _rows(rollback, world), rollback.m2.REFUSALS, 'a refused row') == {'status': 'refused', 'reason': 'rollback_row_refused', 'table': 'voc-participants', 'family': 'participants', 'refused': 'person_malformed'}
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
