---
item: 7.566.00
test: voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_without_the_freeze_the_mark_is_read_to_tell_the_move_and_the_move_is_sticky
digest: 80489debdadfd1f11b8373c7af822cc2b9204921db4cb49a510a021d1de38d8c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 724b6aa1f
tree: 2ed38228b94baf5f87e9a23cf73d0ba85d90ea05
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split, slice A (7.580.00, landed as 7.566.00; voc-mp-d, M3-2's precondition (e4)): after the cut-over's move,
a moved route naming no workspace answers a non-retryable 409 `workspace_required`, the shared routes stay allowed, and
each route's placement is one table line.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_without_the_freeze_the_mark_is_read_to_tell_the_move_and_the_move_is_sticky
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The moved answer is never kept for good: every read after the TTL reads the mark again. (Refitted to 9b39c653f, slice A carried as 7.566.00 with its landing fix and slice B's first half on it: the same break of the same rule.) In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -272,1 +272,1 @@
-            self._moved_for_good, self._moved_to = moved, marked
+            self._moved_for_good, self._moved_to = False, marked
```

## Red

```
_ test_without_the_freeze_the_mark_is_read_to_tell_the_move_and_the_move_is_sticky _
<scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py:143: in test_without_the_freeze_the_mark_is_read_to_tell_the_move_and_the_move_is_sticky
    assert (reads.count, marks.count) == (4, 1)
E   assert (4, 4) == (4, 1)
E     
E     At index 1 diff: 4 != 1
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_without_the_freeze_the_mark_is_read_to_tell_the_move_and_the_move_is_sticky
============================== 1 failed in 0.44s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_without_the_freeze_the_mark_is_read_to_tell_the_move_and_the_move_is_sticky
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

## Reasons

- **tests_item**: The first state is moved; three more reads an hour apart are moved; 4 freeze reads, 1 mark read.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
