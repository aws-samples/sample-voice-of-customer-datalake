---
item: 7.581.00
test: voc-datalake/lambda/shared/test/test_migration_mark_branch.py::test_the_freeze_is_read_by_the_reader_given
digest: 48399351a7f53d457d62a5bbf73e6bcd8594af89fadefe67005bf916820b9c04
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

The route split's slice C1 (7.581.00, voc-mp-d's working 7.598.00; docs/multi-workspace.md (e4), "The scheduled jobs"): after the cut-over's mark, every scheduled job leaves the deployment's branch, not only while frozen (the ingestion ticks, Radar, the memory scanner and retention, the brief dispatch, the heartbeat, the adoption rollup), through `shared/migration_mark.deployment_branch_closed` (the freeze, then the mark, uncached; any mark row is moved; a failed read raises); each role reads the mark; the cost rollup reads the freeze alone and keeps writing `DEPLOYMENT#COST`; the heartbeat's default pass runs only in the workspace the mark names.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_mark_branch.py::test_the_freeze_is_read_by_the_reader_given
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 57 (0ed0a38e1, tree 11802946e), the
gate's own pinned command; pre-judged GO at bdcec3cc8 (voc-eval2's 02:17), judged again here.

## Break

The given read_freeze is ignored and the module's deployment_frozen is always used. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/migration_mark.py
+++ b/voc-datalake/lambda/shared/migration_mark.py
@@ -126,1 +126,1 @@
-    if read_freeze(workspaces):
+    if deployment_frozen(workspaces):  # voc-eval2 break
```

## Red

```
_________________ test_the_freeze_is_read_by_the_reader_given __________________
<scratch>/voc-datalake/lambda/shared/test/test_migration_mark_branch.py:98: in test_the_freeze_is_read_by_the_reader_given
    read.assert_called_once_with(table)
E   AssertionError: Expected 'mock' to be called once. Called 0 times.
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_mark_branch.py::test_the_freeze_is_read_by_the_reader_given
============================== 1 failed in 1.24s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_mark_branch.py::test_the_freeze_is_read_by_the_reader_given
============================== 1 passed in 1.27s ===============================
```

```
============================== 1 passed in 1.27s ===============================
```

```
============================== 1 passed in 1.25s ===============================
```

## Reasons

- **tests_item**: the test pins one of C1's rules, the one the break above breaks.
- **real_path**: it drives the product's own code (migration_mark.py) with only its store, clock or clients faked
  by the test's own fakes (moto where it reads a table); what it asserts is that code's answer.
- **fails_on_break**: with the break above (a break of the rule) it fails at its own assertion: The == 'frozen' check still passes (the MagicMock get_item gives a truthy Item), but read.assert_called_once_with(table) fails because read is never called. Job tests that stand in for deployment_frozen are affected too.
- **not_tautology**: the expected values are the test's literals or the server's own constants; the break changes only
  the product lines above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
