---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_a_digest_recorded_twice_and_held_once_differs
digest: 89a3d17a960e6e8cf3e14041bdfa903c42ab616e6c45cab7e3519c44da33291f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_a_digest_recorded_twice_and_held_once_differs
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Each recorded digest is counted twice in the tally instead of once per record, so the multiset of recorded copies no longer matches the copies held. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -137,1 +137,1 @@
-            tally[(family, bytes.fromhex(digest))] += 1
+            tally[(family, bytes.fromhex(digest))] += 2  # voc-eval2 break
```

## Red

```
______________ test_a_digest_recorded_twice_and_held_once_differs ______________
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_rows.py:152: in test_a_digest_recorded_twice_and_held_once_differs
    assert answer.get('differences') == [{'table': 'voc-aggregates', 'family': STEP, 'missing': 1, 'extra': 0}]
E   AssertionError: assert [{'table': 'v..., 'extra': 0}] == [{'table': 'v..., 'extra': 0}]
E     
E     At index 0 diff: {'table': 'voc-aggregates', 'family': 'settings', 'missing': 3, 'extra': 0} != {'table': 'voc-aggregates', 'family': 'settings', 'missing': 1, 'extra': 0}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_a_digest_recorded_twice_and_held_once_differs
============================== 1 failed in 0.43s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_a_digest_recorded_twice_and_held_once_differs
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (each recorded digest is counted twice in the tally instead of once per record, so the multiset of recorded copies no longer matches the copies held.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert answer['differences'] == [{'missing': 1, 'extra': 0}] fails: missing is 3
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
