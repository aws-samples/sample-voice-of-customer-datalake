---
item: 7.373.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_a_tick_without_the_workspaces_table_cannot_tell_and_raises_after_the_fan_out
digest: fa77d18aa62e2e46f6e8fc5061cbbdc492cbfb4629ec1b56ff731d78ec28a9e3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The migration's freeze row and the first scheduled job that skips the deployment's branch while it is set (3h-M3s-1, "The scheduled jobs" in quiescence): each plugin's ingestion tick.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_a_tick_without_the_workspaces_table_cannot_tell_and_raises_after_the_fan_out
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

A tick with no WORKSPACES_TABLE reads as not frozen and runs. (Refitted at train 57, 7.581.00, to the code as route-split slice C1 left it: the same break of the same rule; the raise is the same, but _deployment_frozen now returns deployment_branch_closed(...), so the not-frozen answer is None instead of False.) (Refitted at train 58, on the landing fix's tree 87e705c5, where the code under the old break moved: In base_ingestor.py a tick with no WORKSPACES_TABLE reads the freeze and the mark as open and runs its deployment-wide run instead of raising.)

```diff
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -184,2 +184,1 @@
-        raise ConfigurationError(
-            "A deployment-wide run needs WORKSPACES_TABLE to read the migration's freeze or the mark")
+        return None  # voc-eval2 break
```

## Red

```
_ test_a_tick_without_the_workspaces_table_cannot_tell_and_raises_after_the_fan_out _
<scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py:126: in test_a_tick_without_the_workspaces_table_cannot_tell_and_raises_after_the_fan_out
    with pytest.raises(ConfigurationError, match="migration's freeze or the mark"):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ConfigurationError
FAILED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_a_tick_without_the_workspaces_table_cannot_tell_and_raises_after_the_fan_out
============================== 1 failed in 0.20s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_a_tick_without_the_workspaces_table_cannot_tell_and_raises_after_the_fan_out
============================== 1 passed in 0.08s ===============================
```

```
============================== 1 passed in 0.08s ===============================
```

```
============================== 1 passed in 0.17s ===============================
```

## Reasons

- **Tests the item.** A tick without the workspaces table cannot tell and raises after the fan out.
- **Real path.** The real freeze read and ingestion tick (`plugins/_shared/base_ingestor.py`, each plugin's handler), against table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a tick with no WORKSPACES_TABLE reads as not frozen and runs), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.373.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.373.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.373.00, taken for voc-eval/248 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
