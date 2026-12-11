---
item: 7.223.00
test: voc-datalake/lambda/engineering/board/test/test_fanout_packs.py::test_a_pack_listing_that_fails_fails_the_fan_out_before_any_row_so_a_retry_can_list_again
digest: 833c4058701ab6e9ffea2d22c8f226e395b6c7eba80bc1b839cff86647c4a351
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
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

A map step never skips a package that has a pack, and a note's dropping is logged (bug 1 of the b- check): the board's fan_out adds every package of the run's connection with a pack, up to the step's shard cap, to a map by packages (shards normalised, a path the shard rule refuses never added, a failed listing failing the fan-out before any row), and tells the coordinator to post a task for each; the run's end moves a note to another package's draft only when all its path citations lie in one other non-root mapped package (a root's or a parent's note never moves; a note about an unmapped package is dropped as before); every dropped note is logged by run, package, tasks, subject and reason, never its claim text.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/board/test/test_fanout_packs.py::test_a_pack_listing_that_fails_fails_the_fan_out_before_any_row_so_a_retry_can_list_again
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0f2ae766f, the carry's base.

## Break

A pack listing that fails is taken as no packages (the fan-out goes on with the coordinator's list).

```diff
diff --git a/voc-datalake/lambda/engineering/board/flow_guard.py b/voc-datalake/lambda/engineering/board/flow_guard.py
--- a/voc-datalake/lambda/engineering/board/flow_guard.py
+++ b/voc-datalake/lambda/engineering/board/flow_guard.py
@@ -279,7 +279,11 @@
         cap = int(flow_step.params.get('shard_cap', 200))
         # (the shards are normal already, `step`; a stored path the shard rule refuses is never added, since its
         # mapper's task could never be posted and the map would wait for it for ever)
-        missing = [package for package in self.packaged(run_id) if package not in shards and _plain(package)]
+        try:
+            listed = self.packaged(run_id)
+        except Exception:
+            listed = ()
+        missing = [package for package in listed if package not in shards and _plain(package)]
         added = missing[:max(0, cap - len(shards))]
         if len(added) < len(missing):
             logger.warning('engineering board: a map step\'s shard cap left packages with a pack out', extra={
```

## Red

```
_ test_a_pack_listing_that_fails_fails_the_fan_out_before_any_row_so_a_retry_can_list_again _
<scratch>/voc-datalake/lambda/engineering/board/test/test_fanout_packs.py:126: in test_a_pack_listing_that_fails_fails_the_fan_out_before_any_row_so_a_retry_can_list_again
    assert status >= 500
E   assert 200 >= 500
FAILED <scratch>/voc-datalake/lambda/engineering/board/test/test_fanout_packs.py::test_a_pack_listing_that_fails_fails_the_fan_out_before_any_row_so_a_retry_can_list_again
============================== 1 failed in 0.81s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/board/test/test_fanout_packs.py::test_a_pack_listing_that_fails_fails_the_fan_out_before_any_row_so_a_retry_can_list_again
============================== 1 passed in 0.58s ===============================
```

```
============================== 1 passed in 0.85s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

## Reasons

- **Tests the item.** A pack listing that fails fails the fan out before any row so a retry can list again.
- **Real path.** The real board (`FlowGuard`, the board API), the real knowledge store's package listing, the real coordinator tool and the real run's end over moto's tables and workspace bucket; the model is never called.
- **Not a tautology.** The expected packages, shards, log fields and drafts are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (a pack listing that fails is taken as no packages (the fan-out goes on with the coordinator's list)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/130 on voc-lead's carry of voc-mp-b's ca2479dd5 as 7.223.00 (tree 77d803f5, at 0f2ae766f), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.223.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
