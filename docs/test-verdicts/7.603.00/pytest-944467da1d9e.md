---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_the_members_named_stay_on_a_later_stops_report
digest: 5355bd33911ada703e40ede7820bddb609d03873e4a60bdbd52f3271bed9f5c5
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_the_members_named_stay_on_a_later_stops_report
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

When a later delta step stops the run, its report empties the names the members step settled instead of keeping them. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -692,7 +692,7 @@
         if stopped is not None:  # an AWS error in a step is the run's own error (exit 2), a refusal its refusal
             errored = stopped['delta_status'] == m1.ERROR
             status, reason = (m1.ERROR, DELTA_ERROR) if errored else (m1.REFUSED, DELTA_REFUSED)
-            return report(status, reason=reason, **stopped, **({'changed': changed} if changed else {}), **shown)
+            return report(status, reason=reason, **stopped, **({'changed': changed} if changed else {}), **{**shown, **dict.fromkeys(named, [])})  # voc-eval2 break
         if changed:
             return report(m1.REFUSED, reason=DELTA_CHANGED, changed=changed, **shown)
         if verify is None:  # no verify yet (M3-3b's): no mark either, the run ends here as before
```

## Red

```
_____________ test_the_members_named_stay_on_a_later_stops_report ______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_run.py:165: in test_the_members_named_stay_on_a_later_stops_report
    assert (report.get('status'), report.get('delta_step'), report.get('members_raised_to_admin')) == (
E   AssertionError: assert ('refused', 'runs', []) == ('refused', '..., ['sub-eve'])
E     
E     At index 2 diff: [] != ['sub-eve']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_the_members_named_stay_on_a_later_stops_report
============================== 1 failed in 1.73s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_the_members_named_stay_on_a_later_stops_report
============================== 1 passed in 1.69s ===============================
```

```
============================== 1 passed in 1.80s ===============================
```

```
============================== 1 passed in 1.87s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (when a later delta step stops the run, its report empties the names the members step settled instead of keeping them.).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (report['status'], report['delta_step'], report['members_raised_to_admin']) == ('refused', 'runs', ['sub-eve']) fails: the last is []
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree ce091766 at d07d4817f885818a811b738ce093d46a3d95b4aa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 00:56 split of d07d4817f's moves.
