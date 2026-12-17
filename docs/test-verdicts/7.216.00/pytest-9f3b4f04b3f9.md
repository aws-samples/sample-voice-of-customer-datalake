---
item: 7.216.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py::test_a_shard_that_is_not_a_plain_path_is_never_taken_by_a_tool_server_or_a_continuation[a-newline]
digest: bfb7fdb957ae27cd6bb81f6ffe35ea21b2d816601afc311d72c26e0d9702f699
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: d07d4817f885818a811b738ce093d46a3d95b4aa
tree: ce091766a6d89fbce1887c5d370395e3648e6927
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A mapper's notes go under its task's package: the board's claim names the map's shard, which the brief takes as a plain repository path only (as do the tool server's environment and a continuation's saved brief), and write_notes writes under it whatever package the model types, saying so when it overrides. In the session path a shard's notes labelled the root `.` are its package's own, while a note citing only code outside the package is still dropped. The run's end logs a mapper task whose notes are not under its package's key, every fanned-out package left with no notes of its own, and a package whose notes were all dropped, with why.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py::test_a_shard_that_is_not_a_plain_path_is_never_taken_by_a_tool_server_or_a_continuation[a-newline]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 9d53c124f, the carry's base.

## Break

The shard is taken as given, any text (`task_shard` returns `raw` unchecked).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/board_client.py b/voc-datalake/lambda/engineering/runtime/harness/board_client.py
--- a/voc-datalake/lambda/engineering/runtime/harness/board_client.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/board_client.py
@@ -170,6 +170,6 @@
     if not isinstance(raw, str) or not raw:
         return ''
     try:
-        return check_sparse_path(raw)
+        return raw
     except RuntimeRefused:
         return ''
```

## Red

```
_ test_a_shard_that_is_not_a_plain_path_is_never_taken_by_a_tool_server_or_a_continuation[a-newline] _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py:469: in test_a_shard_that_is_not_a_plain_path_is_never_taken_by_a_tool_server_or_a_continuation
    assert server.context.brief.shard == ''
E   AssertionError: assert 'tests\nx' == ''
E     
E     + tests
E     + x
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py::test_a_shard_that_is_not_a_plain_path_is_never_taken_by_a_tool_server_or_a_continuation[a-newline]
============================== 1 failed in 1.10s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py::test_a_shard_that_is_not_a_plain_path_is_never_taken_by_a_tool_server_or_a_continuation[a-newline]
============================== 1 passed in 1.06s ===============================
```

```
============================== 1 passed in 1.07s ===============================
```

```
============================== 1 passed in 1.08s ===============================
```

## Reasons

- **Tests the item.** A shard with a newline is taken by neither the tool server's environment nor a continuation's saved brief.
- **Real path.** The real harness: `build_session`, its tool server's environment and `write_notes` over moto S3, with the suite's fake board; the run's end's own `own_notes_agent` and `package_notes` read the key back.
- **Not a tautology.** The expected packages, keys, claims and log fields are the test's own literals, not values the code computed.
- **Fails on the break.** With the break (the shard is taken as given, any text (`task_shard` returns `raw` unchecked).), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/133 on voc-lead's carry of voc-mp-b's 5f973e802 as 7.225.00 (tree 28ff6acf, at 9d53c124f): the test's checkout now holds the files its notes cite (write_notes checks each citation), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/198 on voc-lead's carry of voc-mp-c's e5c7ee976 + 0e31dad55 as 7.279.00 (tree 402f5008, at 8a248978c): its file changed (its note now names a subject, which write_notes requires since 7.279.00), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.216.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 19 (at c9289346d) as 7.216.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.216.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree ce091766 at d07d4817f885818a811b738ce093d46a3d95b4aa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 00:56 split of d07d4817f's moves.
