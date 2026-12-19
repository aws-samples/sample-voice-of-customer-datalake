---
item: 7.310.00
test: voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py::test_a_born_deployment_with_the_redact_seeds_profiles_row_gets_it_too
digest: 83e59494e0e6902cc30ddb128c33ba8dfe9420fa75551b81c9c328bd65ee16d8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: e25cf6149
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

M0c's born row: a deployment born on workspaces gets its platform retention row, empty and stripped, at its core stack's creation, written once by an inline custom resource held to its own reads and the row's put; never on an existing stack, an older table, a profile holding a window, or over a row already there; the readers then answer no window.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py::test_a_born_deployment_with_the_redact_seeds_profiles_row_gets_it_too
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

A stored profiles row stops the write whatever it holds (one of redact seeds, with no window, too).

```diff
diff --git a/voc-datalake/lambda/custom_resources/retention_defaults_born.py b/voc-datalake/lambda/custom_resources/retention_defaults_born.py
--- a/voc-datalake/lambda/custom_resources/retention_defaults_born.py
+++ b/voc-datalake/lambda/custom_resources/retention_defaults_born.py
@@ -49,7 +49,7 @@
     if dynamodb.describe_table(TableName=name)['Table']['CreationDateTime'] < stacks[0]['CreationTime']:
         logger.info(f'The table predates the stack: no row written, its windows move with {MOVE}')
         return _answer('table_predates_stack')
-    if holding := holding_windows(stored_profiles(dynamodb, name)):
+    if (holding := holding_windows(stored_profiles(dynamodb, name))) or stored_profiles(dynamodb, name):
         logger.warning(f'Profiles {", ".join(holding)} hold a window: no row written, they move with {MOVE}')
         return _answer('windows_in_profiles')
     outcome = 'written' if put_empty(dynamodb, name, props['Release']) else 'kept'
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py F [100%]
voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py:103: in test_a_born_deployment_with_the_redact_seeds_profiles_row_gets_it_too
E   AssertionError: assert 'windows_in_profiles' == 'written'
E     
E     - written
E     + windows_in_profiles
FAILED voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py::test_a_born_deployment_with_the_redact_seeds_profiles_row_gets_it_too
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `retention_defaults_born.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py . [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py . [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py . [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

## Reasons

- **Tests the item.** A born deployment with the redact seeds profiles row gets it too.
- **Real path.** The real handler or route (`projects_handler`, `workspaces_handler`, the born row's custom resource) over the suites' moto worlds and stubbed clients; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, codes, rows and outcomes are the test's literals, not values computed by the code under test.
- **Fails on the break.** With the break (a stored profiles row stops the write whatever it holds (one of redact seeds, with no window, too)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/227 on voc-lead's carry of voc-mp-e's S12a-2a, S12a-2b and M0c (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.310.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8): train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
