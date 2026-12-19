---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_command_lines_steps_are_the_real_ones_and_size_lazily
digest: f57ffe0426d5605a88d9cefa1f028b55560ad030492299f4653497f07f370588
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
@@ -506,5 +506,5 @@
         reread=lambda held, holder, default: comparing.participants_again(held, holder, default,
                                                                            at=now().isoformat()),
         write_back=write_back_for(transact, participants_table=tables[routes.PARTICIPANTS_TABLE], now=now, key=key),
-        max_pages=floor, scan_pages=floor,
+        max_pages=floor, scan_pages=wiring.scan_pages(*wiring.participants_size(aws, tables[routes.PARTICIPANTS_TABLE]), floor=floor),  # voc-eval2 break
         size=lambda: wiring.scan_pages(*wiring.participants_size(aws, tables[routes.PARTICIPANTS_TABLE]), floor=floor))
```

## Red

```
________ test_the_command_lines_steps_are_the_real_ones_and_size_lazily ________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:603: in test_the_command_lines_steps_are_the_real_ones_and_size_lazily
    assert aws.client.return_value.describe_table.call_count == 0
E   AssertionError: assert 1 == 0
E    +  where 1 = <MagicMock name='mock.client().describe_table' id='255981420192032'>.call_count
E    +    where <MagicMock name='mock.client().describe_table' id='255981420192032'> = <MagicMock name='mock.client()' id='255981420191696'>.describe_table
E    +      where <MagicMock name='mock.client()' id='255981420191696'> = <MagicMock name='mock.client' id='255981420191024'>.return_value
E    +        where <MagicMock name='mock.client' id='255981420191024'> = <MagicMock id='255981420190016'>.client
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_command_lines_steps_are_the_real_ones_and_size_lazily
============================== 1 failed in 1.82s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_command_lines_steps_are_the_real_ones_and_size_lazily
============================== 1 passed in 1.82s ===============================
```

```
============================== 1 passed in 1.80s ===============================
```

```
============================== 1 passed in 1.79s ===============================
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
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
