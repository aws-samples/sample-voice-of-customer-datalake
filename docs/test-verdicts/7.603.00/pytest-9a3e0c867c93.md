---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_last_check.py::test_an_unsubscribe_since_the_delta_is_carried_re_copied_checked_and_named
digest: 6603b66fd97180488eca43425dc5d2b254c2bbb24ca2a8a44a1b1b46b692269c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_last_check.py::test_an_unsubscribe_since_the_delta_is_carried_re_copied_checked_and_named
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A new carry is named in the answer but never written to default. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_last_check.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check.py
@@ -355,1 +355,1 @@
-            if not carry['earlier'] and not _carried(store, ws, digest_key, carry, renew):
+            if carry['earlier'] and not _carried(store, ws, digest_key, carry, renew):  # voc-eval2 break
```

## Red

```
__ test_an_unsubscribe_since_the_delta_is_carried_re_copied_checked_and_named __
<scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py:101: in test_an_unsubscribe_since_the_delta_is_carried_re_copied_checked_and_named
    assert (_copy(world).get('status'), _copy(world).get('unsubscribed_at')) == ('unsubscribed', '2026-12-08T10:00:00+00:00')
E   AssertionError: assert ('active', None) == ('unsubscribe...:00:00+00:00')
E     
E     At index 0 diff: 'active' != 'unsubscribed'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_an_unsubscribe_since_the_delta_is_carried_re_copied_checked_and_named
============================== 1 failed in 0.88s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_an_unsubscribe_since_the_delta_is_carried_re_copied_checked_and_named
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.83s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a new carry is named in the answer but never written to default.).
- **real_path**: it drives the product's own code (migration_last_check.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (_copy(world).get('status'), _copy(world).get('unsubscribed_at')) == ('unsubscribed', ...) fails: default's copy is still active
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
