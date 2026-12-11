---
item: 7.353.00
test: voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py::TestTheDeploymentsErasureReachesEveryPinReply::test_a_workspace_whose_pin_reply_is_changed_has_its_exports_cleared
digest: 6d050b0d040057fe0db06cad9202db5b40702a3f0355c02262dfb0b76767de4a
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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
@@ -181,7 +181,7 @@ class PinReplyEraser:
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestTheDeploymentsErasureReachesEveryPinReply.test_a_workspace_whose_pin_reply_is_changed_has_its_exports_cleared _
voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py:221: in test_a_workspace_whose_pin_reply_is_changed_has_its_exports_cleared
    assert _versions(aws, f'ws/{WS}/exports/') == []
E   AssertionError: assert ['ws/ws_01JC3...e-export.zip'] == []
E     
E     Left contains 3 more items, first extra item: 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/exports/ex_01JC3Q8ZK6V7W9X2Y4A5B6C7D1/work/cd-0'
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py::TestTheDeploymentsErasureReachesEveryPinReply::test_a_workspace_whose_pin_reply_is_changed_has_its_exports_cleared
============================== 1 failed in 0.68s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py .            [100%]

============================== 1 passed in 0.68s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py .            [100%]

============================== 1 passed in 0.67s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py .            [100%]

============================== 1 passed in 0.68s ===============================
```

## Reasons

What it asserts: A workspace's export holds its pins since 7.353.00 (``prototype_pins``): the deployment's erasure that de-identifies a reply in A closes and clears A's exports; B, whose replies never name the address, keeps its. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: the erasure that changes a workspace's pin reply no longer closes its exports: `exports.note_workspace(self.run, scope, self._aggregates)` replaced by `pass` in `jobs/retention/pins.py`. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
- **Re-recorded** by voc-eval3/1: train 15's frozen sha (de1b9b9d9): the entry moved with 7.390.00's record-time changes; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 30's frozen sha (5a86bab0d) with voc-mp-k's landing fix staged (tree ad970e4a): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
