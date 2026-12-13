---
item: 7.581.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_once_moved_the_tick_fans_out_then_skips_its_deployment_wide_run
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

The route split's slice C1 (7.581.00, voc-mp-d's working 7.598.00; docs/multi-workspace.md (e4), "The scheduled jobs"): after the cut-over's mark, every scheduled job leaves the deployment's branch, not only while frozen (the ingestion ticks, Radar, the memory scanner and retention, the brief dispatch, the heartbeat, the adoption rollup), through `shared/migration_mark.deployment_branch_closed` (the freeze, then the mark, uncached; any mark row is moved; a failed read raises); each role reads the mark; the cost rollup reads the freeze alone and keeps writing `DEPLOYMENT#COST`; the heartbeat's default pass runs only in the workspace the mark names.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_once_moved_the_tick_fans_out_then_skips_its_deployment_wide_run
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 57 (0ed0a38e1, tree 11802946e), the
gate's own pinned command; pre-judged GO at bdcec3cc8 (voc-eval2's 02:17), judged again here.

## Break

The tick's skip reason is put back to always say deployment_frozen. In the scratch tree:

```diff
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -299,1 +299,1 @@
-            return {"status": "skipped", "reason": branch_skip(closed)}
+            return {"status": "skipped", "reason": "deployment_frozen"}  # voc-eval2 break
```

## Red

```
_____ test_once_moved_the_tick_fans_out_then_skips_its_deployment_wide_run _____
<scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py:95: in test_once_moved_the_tick_fans_out_then_skips_its_deployment_wide_run
    assert result == {'status': 'skipped', 'reason': 'deployment_moved'}
E   AssertionError: assert {'status': 's...yment_frozen'} == {'status': 's...oyment_moved'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'reason': 'deployment_frozen'} != {'reason': 'deployment_moved'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_once_moved_the_tick_fans_out_then_skips_its_deployment_wide_run
============================== 1 failed in 0.11s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_once_moved_the_tick_fans_out_then_skips_its_deployment_wide_run
============================== 1 passed in 0.09s ===============================
```

```
============================== 1 passed in 0.09s ===============================
```

```
============================== 1 passed in 0.09s ===============================
```

## Reasons

- **tests_item**: the test pins one of C1's rules, the one the break above breaks.
- **real_path**: it drives the product's own code (base_ingestor.py) with only its store, clock or clients faked
  by the test's own fakes (moto where it reads a table); what it asserts is that code's answer.
- **fails_on_break**: with the break above (C1's own change put back) it fails at its own assertion: assert result == {'status': 'skipped', 'reason': 'deployment_moved'} fails.
- **not_tautology**: the expected values are the test's literals or the server's own constants; the break changes only
  the product lines above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
