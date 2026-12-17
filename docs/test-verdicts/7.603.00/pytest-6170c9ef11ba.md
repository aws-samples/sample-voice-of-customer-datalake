---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_command_lines_steps_are_the_real_ones_and_size_lazily
digest: 563faa10aace1ea2f83370a859b477a51fe30425a9526fa010a98affd407c148
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: 0d356a131
tree: cef37354e41af05cd238c97505969e12e18e2d15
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_command_lines_steps_are_the_real_ones_and_size_lazily
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Rollback_steps_for sizes the tokens' Scan eagerly at build time (DescribeTable read when the steps are made) instead of only when size() is asked. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -504,7 +504,7 @@
         reread=lambda held, holder, default: comparing.participants_again(held, holder, default,
                                                                            at=now().isoformat()),
         write_back=write_back_for(transact, participants_table=tables[routes.PARTICIPANTS_TABLE], now=now, key=key),
-        max_pages=floor, scan_pages=floor,
+        max_pages=floor, scan_pages=wiring.scan_pages(*wiring.participants_size(aws, tables[routes.PARTICIPANTS_TABLE]), floor=floor),  # voc-eval2 break
         size=lambda: wiring.scan_pages(*wiring.participants_size(aws, tables[routes.PARTICIPANTS_TABLE]), floor=floor))
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py F               [100%]
voc-datalake/lambda/shared/test/test_migrate_rollback.py:600: in test_the_command_lines_steps_are_the_real_ones_and_size_lazily
E   AssertionError: assert 1 == 0
E    +  where 1 = <MagicMock name='mock.client().describe_table' id='247201973997248'>.call_count
E    +    where <MagicMock name='mock.client().describe_table' id='247201973997248'> = <MagicMock name='mock.client()' id='247201973996912'>.describe_table
E    +      where <MagicMock name='mock.client()' id='247201973996912'> = <MagicMock name='mock.client' id='247201973996240'>.return_value
E    +        where <MagicMock name='mock.client' id='247201973996240'> = <MagicMock id='247201973995232'>.client
FAILED voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_command_lines_steps_are_the_real_ones_and_size_lazily
========================= 1 failed, 1 warning in 0.49s =========================
```

## Green

After `migrate_rollback.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py .               [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py .               [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py .               [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (rollback_steps_for sizes the tokens' Scan eagerly at build time (DescribeTable read when the steps are made) instead of only when size() is asked.).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert aws.client.return_value.describe_table.call_count == 0  (in the test function itself)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 46489e50f, tree 2f0adac5), for its own evaluator, voc-eval2: train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 0d356a131, tree cef37354): train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
