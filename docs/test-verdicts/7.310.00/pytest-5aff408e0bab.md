---
item: 7.310.00
test: voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py::test_an_existing_stack_switched_on_writes_nothing[UPDATE_IN_PROGRESS]
digest: 647547dc2883fffceea809ec66d1cb0fc2e2dfdb54a97a8e437de86766b9d116
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M0c's born row: a deployment born on workspaces gets its platform retention row, empty and stripped, at its core stack's creation, written once by an inline custom resource held to its own reads and the row's put; never on an existing stack, an older table, a profile holding a window, or over a row already there; the readers then answer no window.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py::test_an_existing_stack_switched_on_writes_nothing[UPDATE_IN_PROGRESS]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

An existing stack switched on writes the row too (any stack status).

```diff
diff --git a/voc-datalake/lambda/custom_resources/retention_defaults_born.py b/voc-datalake/lambda/custom_resources/retention_defaults_born.py
--- a/voc-datalake/lambda/custom_resources/retention_defaults_born.py
+++ b/voc-datalake/lambda/custom_resources/retention_defaults_born.py
@@ -42,7 +42,7 @@
     stacks = cloudformation.describe_stacks(StackName=event['StackId']).get('Stacks') or []
     if not stacks:
         raise LookupError(f"DescribeStacks named no stack {event['StackId']}")
-    if stacks[0]['StackStatus'] != 'CREATE_IN_PROGRESS':
+    if stacks[0]['StackStatus'] == 'never':
         logger.info(f'Not a born deployment: no row written, its windows move with {MOVE}')
         return _answer('not_a_new_stack')
     name = props['TableName']
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py F [100%]
voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py:153: in test_an_existing_stack_switched_on_writes_nothing
E   AssertionError: assert 'written' == 'not_a_new_stack'
E     
E     - not_a_new_stack
E     + written
FAILED voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py::test_an_existing_stack_switched_on_writes_nothing[UPDATE_IN_PROGRESS]
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `retention_defaults_born.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py . [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py . [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py . [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An existing stack switched on writes nothing.
- **Real path.** The real handler or route (`projects_handler`, `workspaces_handler`, the born row's custom resource) over the suites' moto worlds and stubbed clients; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, codes, rows and outcomes are the test's literals, not values computed by the code under test.
- **Fails on the break.** With the break (an existing stack switched on writes the row too (any stack status)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/227 on voc-lead's carry of voc-mp-e's S12a-2a, S12a-2b and M0c (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.310.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
