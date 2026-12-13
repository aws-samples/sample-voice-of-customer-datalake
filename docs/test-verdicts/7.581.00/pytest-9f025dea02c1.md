---
item: 7.581.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_without_the_freeze_the_tick_fans_out_then_runs_as_before
digest: ae700f2f0e19b7a6c471ea02781dae0a9405f43a9023a761ee357ebe28a7e7ce
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 11802946e7cd315e53cf9590c7c39af2622ad15f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_without_the_freeze_the_tick_fans_out_then_runs_as_before
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 57 (0ed0a38e1, tree 11802946e), the
gate's own pinned command; pre-judged GO at bdcec3cc8 (voc-eval2's 02:17), judged again here.

## Break

The tick is put back to reading the freeze alone, so the mark is not read when there is no freeze. In the scratch tree:

```diff
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -182,1 +182,1 @@
-    return deployment_branch_closed(_workspaces_table(), read_freeze=deployment_frozen)
+    return deployment_frozen(_workspaces_table())  # voc-eval2 break
```

## Red

```
________ test_without_the_freeze_the_tick_fans_out_then_runs_as_before _________
<scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py:84: in test_without_the_freeze_the_tick_fans_out_then_runs_as_before
    assert order == [FAN_OUT, READ, MARK_READ, call.run(None)]
E   AssertionError: assert [call.fan_out...all.run(None)] == [call.fan_out...all.run(None)]
E     
E     At index 2 diff: call.run(None) != call.get_item(Key={'pk': 'MIGRATION#mark', 'sk': 'mark'}, ConsistentRead=True, ProjectionExpression='#a0, #a1, #a2', ExpressionAttributeNames={'#a0': 'pk', '#a1': 'sk', '#a2': 'migrated_to'})
E     Right contains one more item: call.run(None)
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_without_the_freeze_the_tick_fans_out_then_runs_as_before
============================== 1 failed in 0.26s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_without_the_freeze_the_tick_fans_out_then_runs_as_before
============================== 1 passed in 0.20s ===============================
```

```
============================== 1 passed in 0.21s ===============================
```

```
============================== 1 passed in 0.20s ===============================
```

## Reasons

- **tests_item**: the test pins one of C1's rules, the one the break above breaks.
- **real_path**: it drives the product's own code (base_ingestor.py) with only its store, clock or clients faked
  by the test's own fakes (moto where it reads a table); what it asserts is that code's answer.
- **fails_on_break**: with the break above (C1's own change put back) it fails at its own assertion: assert order == [FAN_OUT, READ, MARK_READ, call.run(None)] fails because MARK_READ is missing.
- **not_tautology**: the expected values are the test's literals or the server's own constants; the break changes only
  the product lines above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
