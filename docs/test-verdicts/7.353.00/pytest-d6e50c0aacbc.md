---
item: 7.353.00
test: voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py::TestTheDeploymentsErasureReachesEveryPinReply::test_a_workspace_whose_pin_reply_is_changed_has_its_exports_cleared
digest: 986fc0cf8c3c78342c6eeb45fb4338e0eba94c95dd93ea3f5bc57a743cf57b89
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's export holds its prototypes' pins, and an erasure that changes a workspace's pin closes its exports (part 3b of slice 3h-S7 of docs/multi-workspace.md's project plan).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py::TestTheDeploymentsErasureReachesEveryPinReply::test_a_workspace_whose_pin_reply_is_changed_has_its_exports_cleared
```

## Break

The erasure that changes a workspace's pin reply no longer closes its exports: `exports.note_workspace(self.run, scope, self._aggregates)` replaced by `pass` in `jobs/retention/pins.py`. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/pins.py b/voc-datalake/lambda/jobs/retention/pins.py
index f155711ca..32ef1bb96 100644
--- a/voc-datalake/lambda/jobs/retention/pins.py
+++ b/voc-datalake/lambda/jobs/retention/pins.py
@@ -181,7 +181,7 @@
             if scope is not None:
                 # Its exports copy the pin since 7.353.00 (prototype_pins): closed before the write, cleared by the
                 # ``exports`` phase, as a project row's are (project_people.py ``_erase_row``).
-                exports.note_workspace(self.run, scope, self._aggregates)
+                pass
             self._record(scope, record, 'deidentifying')
             if self._write(scope, current, replies):
                 self._record(scope, f'{record}#done', 'deidentified')
```

## Red

```
_ TestTheDeploymentsErasureReachesEveryPinReply.test_a_workspace_whose_pin_reply_is_changed_has_its_exports_cleared _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py:221: in test_a_workspace_whose_pin_reply_is_changed_has_its_exports_cleared
    assert _versions(aws, f'ws/{WS}/exports/') == []
E   AssertionError: assert ['ws/ws_01JC3...e-export.zip'] == []
E     
E     Left contains 3 more items, first extra item: 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/exports/ex_01JC3Q8ZK6V7W9X2Y4A5B6C7D1/work/cd-0'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py::TestTheDeploymentsErasureReachesEveryPinReply::test_a_workspace_whose_pin_reply_is_changed_has_its_exports_cleared
============================== 1 failed in 0.62s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py::TestTheDeploymentsErasureReachesEveryPinReply::test_a_workspace_whose_pin_reply_is_changed_has_its_exports_cleared
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

## Reasons

What it asserts: A workspace's export holds its pins since 7.353.00 (``prototype_pins``): the deployment's erasure that de-identifies a reply in A closes and clears A's exports; B, whose replies never name the address, keeps its. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: the erasure that changes a workspace's pin reply no longer closes its exports: `exports.note_workspace(self.run, scope, self._aggregates)` replaced by `pass` in `jobs/retention/pins.py`. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
- **Re-recorded** by voc-eval3/1: train 15's frozen sha (de1b9b9d9): the entry moved with 7.390.00's record-time changes; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 30's frozen sha (5a86bab0d) with voc-mp-k's landing fix staged (tree ad970e4a): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
