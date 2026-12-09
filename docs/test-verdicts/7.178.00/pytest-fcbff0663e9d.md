---
item: 7.178.00
test: voc-datalake/lambda/jobs/retention/test/test_unnamed_copy_review.py::test_a_workspace_items_unnamed_copy_is_kept_and_listed
digest: c216e08c5dc381af83d42dca833e560b65fffe245d88313e3f13b40d774fea34
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: 033a5de5f23453198658b1a67e68c0927a683bc3
tree: 44e0391e5d52fc5e99aaeffcb57b573e9ba9d5f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The same fix in a workspace. A workspace item's raw copy, under the workspace's own raw root but not the item's own
archive, is kept and listed for review when the item is erased, instead of being kept and listed nowhere.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_unnamed_copy_review.py::test_a_workspace_items_unnamed_copy_is_kept_and_listed
```

The command was run on the same scratch tree as this item's other verdict (97122ab28 plus the staged
`shared/retention.py` and test file, `cmp`-equal), with `-c`, `--rootdir` and the node id pointing into it
(`<scratch>`). Interpreter: CPython 3.15.2.

## Break

The folder filter put back, in the scratch tree:

```diff
diff --git a/voc-datalake/lambda/shared/retention.py b/voc-datalake/lambda/shared/retention.py
--- a/voc-datalake/lambda/shared/retention.py
+++ b/voc-datalake/lambda/shared/retention.py
@@ -564,6 +564,8 @@
     root = raw_root(item_scope(item))
     if not key.startswith(root):
         return key
+    if not key.removeprefix(root).startswith(_WHOLE_UPLOAD_FOLDERS):
+        return None
     # The item's own per-item copy (in a whole-file folder a versioned one only: ``_own_raw_key``) goes with it. Any
     # other key under the root, in any folder, is one the per-item delete does not take: listed, never left unsaid.
     return None if item_raw_objects(item, bucket) is not None else key
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____________ test_a_workspace_items_unnamed_copy_is_kept_and_listed ____________
voc-datalake/lambda/jobs/retention/test/test_unnamed_copy_review.py:65: in test_a_workspace_items_unnamed_copy_is_kept_and_listed
    assert _after(aws, other) == (True, [other])
E   AssertionError: assert (True, []) == (True, ['ws/w.../01/r9.json'])
E     
E     At index 1 diff: [] != ['ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/raw/tickets/2026/01/01/r9.json']
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_unnamed_copy_review.py::test_a_workspace_items_unnamed_copy_is_kept_and_listed
============================== 1 failed in 0.52s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_unnamed_copy_review.py .    [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_unnamed_copy_review.py .    [100%]

============================== 1 passed in 0.52s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_unnamed_copy_review.py .    [100%]

============================== 1 passed in 0.54s ===============================
```

## Reasons

- **tests_item**: after the real erasure of a workspace item, the copy it pointed at (`ws/<ws>/raw/tickets/…/r9.json`,
  not its own archive) is still in the bucket and on the review list. That is kept and listed, within the item's own
  workspace.
- **real_path**: the real erasure job over moto's table and bucket; the AWS store is the only fake.
- **fails_on_break**: with the folder filter back, the review list is empty. That is red at its own assertion.
- **not_tautology**: the expected key is the one the test wrote.
- **stable_3x**: three green runs, 1 passed each.
- **runs_in_gate**: a module-level `test_` function under the testpaths, with no skip mark.
- **Judged again** by voc-eval/75 on tree 2db1fdb8 (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier record's break named a paste folder constant the carry no longer has (its first run here was red only by a NameError, and the record made from it at once was replaced by this one); the break is now the folder filter on the whole-file folders alone, red at the assertion.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
