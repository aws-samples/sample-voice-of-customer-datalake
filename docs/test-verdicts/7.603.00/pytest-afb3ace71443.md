---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_each_write_back_carries_a_token_of_the_run_and_the_row
digest: cac4b33ac33e2fc797def94eec7698d259ae5a981cec934d5c7f8ecbd2a649d4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: a21d6448c
tree: e11753dcf04c1787d0ce212e5520c8bbcd665b41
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_each_write_back_carries_a_token_of_the_run_and_the_row
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The write-back's request token is of the row alone, not the run, so another run's write-back of the same row reuses it. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -466,7 +466,7 @@
             try:
                 # the run's and the row's token: a retry of a write that landed (its answer lost) is idempotent,
                 # never read as unsubscribed already (DynamoDB keeps a token ten minutes)
-                token = m2.copier.keyed_digest(digest_key, f"{holder}#{entry['pk']}#{entry['sk']}")[:36]
+                token = m2.copier.keyed_digest(digest_key, f"{entry['pk']}#{entry['sk']}")[:36] # voc-eval2 break
                 transact(TransactItems=write_back_items(entry, table=participants_table, default=default,
                                                         holder=holder, at=now().isoformat(), key=digest_key),
                          ClientRequestToken=token)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py F  [100%]
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py:284: in test_each_write_back_carries_a_token_of_the_run_and_the_row
E   AssertionError: assert 2 == 3
E    +  where 2 = len({'7f9d4eb360398427b69712ddc849d0acbf8a', 'afa8177770457842712b88a8846d5f507225'})
FAILED voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_each_write_back_carries_a_token_of_the_run_and_the_row
========================= 1 failed, 1 warning in 0.87s =========================
```

## Green

After `migrate_rollback.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py .  [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py .  [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py .  [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the write-back's request token is of the row alone, not the run, so another run's write-back of the same row reuses it.).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert len({tokens[0], tokens[2], tokens[3]}) == 3
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's final carry (at a21d6448c, tree e11753dc), for its own evaluator, voc-eval2: train 7.610.00's final carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
