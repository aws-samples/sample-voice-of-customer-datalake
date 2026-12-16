---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_m3_reread.py::test_the_reread_renews_the_runs_own_hold
digest: 3085916c69e4185c3084a96cd24ed969131ee8e871cd3c6a8b9490f02abde4be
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_m3_reread.py::test_the_reread_renews_the_runs_own_hold
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The re-read renews the hold as default's workspace id instead of the run's holder. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_m3_checks.py
+++ b/voc-datalake/scripts/workspaces/migration_m3_checks.py
@@ -78,3 +78,3 @@
-    renew = partial(held.renew_lock, holder)
-    try:
-        return last_check.last_check_rows(held, default, renew, at=at,
+    renew = partial(held.renew_lock, default) # voc-eval2 break
+    try:
+        return last_check.last_check_rows(held, default, renew, at=at,
```

## Red

```
___________________ test_the_reread_renews_the_runs_own_hold ___________________
<scratch>/voc-datalake/lambda/shared/test/test_migration_m3_reread.py:105: in test_the_reread_renews_the_runs_own_hold
    assert set(held.renewed) == {HOLDER}
E   AssertionError: assert {'ws_01M9ZBJH...BBWV0B59FNPK'} == {'migration-m3-reread1'}
E     
E     Extra items in the left set:
E     'ws_01M9ZBJH0RWJ63BBWV0B59FNPK'
E     Extra items in the right set:
E     'migration-m3-reread1'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_m3_reread.py::test_the_reread_renews_the_runs_own_hold
============================== 1 failed in 0.80s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_m3_reread.py::test_the_reread_renews_the_runs_own_hold
============================== 1 passed in 0.74s ===============================
```

```
============================== 1 passed in 0.73s ===============================
```

```
============================== 1 passed in 0.82s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the re-read renews the hold as default's workspace id instead of the run's holder.).
- **real_path**: it drives the product's own code (migration_m3_checks.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert set(held.renewed) == {HOLDER}
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
