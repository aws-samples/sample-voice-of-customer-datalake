---
item: 7.125.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py::test_a_continuation_loads_the_saved_session_by_its_id_in_a_new_process
digest: e26ab097cd8696ce376dcbf20c2eced9da8097d9100307ed307ede730bce93c4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 431b352de
tree: 34a7ec1c05f9d201656d1e905445c9da3e5599e6
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Kiro harness's continuation test no longer fails under load. It reads only the continuing session's own
transcript chunks, and it forces the order (the first session's checkpoint saved before its text) in which the old
read picked up the paused session's chunks. It still proves that a continuation in a new process loads the saved
session by its id, replays its history and records it once. No product code changes.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py::test_a_continuation_loads_the_saved_session_by_its_id_in_a_new_process
```

The command was run on a scratch tree: 1ae65f020 (the commit the change is staged on, a descendant of 431b352de)
plus the staged test file, checked byte-equal with `cmp`. `-c`, `--rootdir` and the node id point into that tree
(`<scratch>`). Interpreter: CPython 3.15.2.

Also seen, outside the verdict's break: with the test's old read put back (every chunk in the store, `_events(w)`,
in place of `_own_events(w)`), the forced order is red, `assert 'first half' not in [None, None, None, 'first half',
None, None]`. That is the flake the release removes.

## Break

The continuation's `session/load` no longer marks the replayed history as a replay, so it is neither counted nor
kept out of the session's own record (`harness/kiro.py`, `load`), in the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/kiro.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/kiro.py
@@ -802,5 +802,5 @@
         """``session/load`` of the restored session (its history replayed, counted, not recorded again): whether it
         loaded, and why not. A load that times out is a crash; one kiro-cli refuses opens a new session instead."""
-        self.session_id, self.replaying = session_id, True
+        self.session_id, self.replaying = session_id, False
         try:
             self.acp.wait(self.acp.request('session/load', {'sessionId': session_id, 'cwd': self.work,
```

## Red

```
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
collected 1 item
____ test_a_continuation_loads_the_saved_session_by_its_id_in_a_new_process ____
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py:262: in test_a_continuation_loads_the_saved_session_by_its_id_in_a_new_process
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py:282: in _loads_the_saved_session
E   assert 0 >= 2
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py::test_a_continuation_loads_the_saved_session_by_its_id_in_a_new_process
============================== 1 failed in 0.95s ===============================
```

## Green

Restored from a byte copy (`cmp` equal to the staged tree's file), then three runs:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py::test_a_continuation_loads_the_saved_session_by_its_id_in_a_new_process
============================== 1 passed in 0.45s ===============================
```

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py::test_a_continuation_loads_the_saved_session_by_its_id_in_a_new_process
============================== 1 passed in 0.43s ===============================
```

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py::test_a_continuation_loads_the_saved_session_by_its_id_in_a_new_process
============================== 1 passed in 0.39s ===============================
```

## Reasons

- **tests_item**: the item is that this test is right and deterministic. It forces the order the old read got
  wrong, and checks what the continuation does on the wire and in its record:
  - `session/load` with the saved id, and no `session/new`;
  - the continue prompt;
  - its `acp_session` event loaded, with the replayed history counted (`replayed >= 2`);
  - all of it read from that session's own chunks, and the first session's 'first half' from the first session's
    own chunks.
- **real_path**: the real Kiro adapter and harness run, driving a fake kiro-cli executable over ACP (the process
  launch, the edge). The store is the harness's in-memory test store.
- **fails_on_break**: breaking the product's replay marking turns it red at its own assertion, `assert 0 >= 2`.
  Separately, the old read is red on the forced order (above).
- **not_tautology**: the expected id, method names, prompt text and 'first half' are the fake's scenario and the
  test's constants, never values computed by the code under test.
- **stable_3x**: three green runs, 1 passed each. The order is forced by the fake's scenario, not by a sleep or a
  clock.
- **runs_in_gate**: a module-level `test_` function in a `test/` folder under the testpaths, with no skip mark. The
  brief resolves it.
