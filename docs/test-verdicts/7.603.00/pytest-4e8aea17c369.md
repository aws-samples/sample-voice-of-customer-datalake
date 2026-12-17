---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_held_record_past_the_read_backs_page_count_is_never_read
digest: fa66a68b0e69135a8280b72393e2497b918e7f282d2702a4c5a79ee7070d4ddd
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_held_record_past_the_read_backs_page_count_is_never_read
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Held records past the checkpoint's page count are read too, so a stale page-99 record's digest is taken off the tally. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_readback.py b/voc-datalake/scripts/workspaces/migration_readback.py
--- a/voc-datalake/scripts/workspaces/migration_readback.py
+++ b/voc-datalake/scripts/workspaces/migration_readback.py
@@ -154,7 +154,7 @@
         if batch is None:
             return judged
         for row in batch:
-            if int(str(row['sk']).removeprefix(prefix)) > pages:
+            if int(str(row['sk']).removeprefix(prefix)) > pages + 1000:  # voc-eval2 break
                 continue   # an earlier read-back of this pass's page past the count
             for digest in routes.unpacked_digests(row):
                 tally[(family, bytes.fromhex(digest))] -= 1
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_readback.py F             [100%]
voc-datalake/lambda/shared/test/test_migration_readback.py:231: in test_a_held_record_past_the_read_backs_page_count_is_never_read
E   AssertionError: assert 'refused' == 'ready'
E     
E     - ready
E     + refused
FAILED voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_held_record_past_the_read_backs_page_count_is_never_read
========================= 1 failed, 1 warning in 1.18s =========================
```

## Green

After `migration_readback.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_readback.py .             [100%]
========================= 1 passed, 1 warning in 1.12s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_readback.py .             [100%]
========================= 1 passed, 1 warning in 1.05s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_readback.py .             [100%]
========================= 1 passed, 1 warning in 1.14s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (held records past the checkpoint's page count are read too, so a stale page-99 record's digest is taken off the tally.).
- **real_path**: it drives the product's own code (migration_readback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _verify(readback, world)['status'] == 'ready' (the second one) fails: 'refused' (objects_differ, raw extra 1)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's final carry (at a21d6448c, tree e11753dc), for its own evaluator, voc-eval2: train 7.610.00's final carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
