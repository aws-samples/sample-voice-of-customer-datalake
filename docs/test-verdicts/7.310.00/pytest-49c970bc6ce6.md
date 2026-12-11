---
item: 7.310.00
test: voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py::test_a_row_written_meanwhile_is_kept_by_the_condition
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py::test_a_row_written_meanwhile_is_kept_by_the_condition
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

A row kept by the condition is answered as written.

```diff
diff --git a/voc-datalake/lambda/custom_resources/retention_defaults_born.py b/voc-datalake/lambda/custom_resources/retention_defaults_born.py
--- a/voc-datalake/lambda/custom_resources/retention_defaults_born.py
+++ b/voc-datalake/lambda/custom_resources/retention_defaults_born.py
@@ -83,7 +83,7 @@
     try:
         dynamodb.put_item(TableName=table_name, Item=item, ConditionExpression='attribute_not_exists(pk)')
     except dynamodb.exceptions.ConditionalCheckFailedException:
-        written = False
+        written = True
     return written
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py F [100%]
voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py:146: in test_a_row_written_meanwhile_is_kept_by_the_condition
E   AssertionError: assert 'written' == 'kept'
E     
E     - kept
E     + written
FAILED voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py::test_a_row_written_meanwhile_is_kept_by_the_condition
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `retention_defaults_born.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_retention_defaults_born.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A row written meanwhile is kept by the condition.
- **Real path.** The real handler or route (`projects_handler`, `workspaces_handler`, the born row's custom resource) over the suites' moto worlds and stubbed clients; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, codes, rows and outcomes are the test's literals, not values computed by the code under test.
- **Fails on the break.** With the break (a row kept by the condition is answered as written), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/227 on voc-lead's carry of voc-mp-e's S12a-2a, S12a-2b and M0c (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. Its earlier break's lines moved (S12a-2a's check now sits between them), so it is on the same rule at the code's new place. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.310.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
