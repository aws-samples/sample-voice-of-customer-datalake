---
item: 7.149.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_approval.py::test_a_run_waiting_at_its_approval_step_drafts_its_packs
digest: f6d07c9a3ea51a418e647ee7b71c1ba5dcfe6d8da848a1c0dd963f7093b1b9d7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: c0f32e83c
tree: 9bc32fb32c02686fc2ca35cb2a8ef2db413197a8
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An Understand run that finishes its steps and waits at its approval step now drafts its knowledge packs there, so
its approver has a draft to approve. Before, the draft read only an ended run's META, and nothing was drafted until
someone stopped the run. It is still once per run: the run's later end drafts nothing more.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_approval.py::test_a_run_waiting_at_its_approval_step_drafts_its_packs
```

The command was run on a scratch tree: c0f32e83c plus the change's staged runtime files (`runtime/handler.py`,
`runtime/runs.py`, `runtime/understand_end.py` and the two new test files), each checked byte-equal with `cmp` to
the final tree 9bc32fb3. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`). Interpreter: CPython
3.15.2.

## Break

The draft reads an ended run's META only again (the `at_approval` fallback dropped), in the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/understand_end.py
+++ b/voc-datalake/lambda/engineering/runtime/understand_end.py
@@ -200,8 +200,6 @@
 def _draft(run_id: str, *, client: Any, table: str, workspace: Any, store: PackStore,
            remaining_ms: Callable[[], int] | None, at_approval: bool = False) -> PackDrafts:
     meta = ended_meta(client, table, run_id)
-    if meta is None and at_approval:
-        meta = waiting_meta(client, table, run_id)
     if meta is None:
         return PackDrafts(NOT_ENDED)
     connection, commit = string_attr(meta, 'connection'), string_attr(meta, 'commit')
```

Also seen, not the recorded break: with the run's once-per-run claim ignored in `_draft`,
`test_the_end_after_the_approval_draft_drafts_nothing_more` in the same file goes red. So the approval draft and the
run's later end never draft twice.

## Red

```
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
collected 1 item
___________ test_a_run_waiting_at_its_approval_step_drafts_its_packs ___________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_approval.py:54: in test_a_run_waiting_at_its_approval_step_drafts_its_packs
E   AssertionError: assert 'not_ended' == 'drafted'
E     
E     - drafted
E     + not_ended
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_approval.py::test_a_run_waiting_at_its_approval_step_drafts_its_packs
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (`cmp` equal to the staged file), then three runs:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_approval.py::test_a_run_waiting_at_its_approval_step_drafts_its_packs
============================== 1 passed in 0.37s ===============================
```

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_approval.py::test_a_run_waiting_at_its_approval_step_drafts_its_packs
============================== 1 passed in 0.35s ===============================
```

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_approval.py::test_a_run_waiting_at_its_approval_step_drafts_its_packs
============================== 1 passed in 0.35s ===============================
```

## Reasons

- **tests_item**: a run waiting at `flow:approval` is drafted (outcome `drafted`) and its once-per-run row is
  written. That is the approver getting a draft.
- **real_path**: the real `understand_end.draft_pack` with `at_approval`, over moto's table and bucket. The AWS store
  is the only fake.
- **fails_on_break**: reading an ended META only answers `not_ended`. That is red at its own assertion.
- **not_tautology**: the expected outcome is a literal.
- **stable_3x**: three green runs, 1 passed each, with no clock or sleep.
- **runs_in_gate**: a module-level `test_` function under the testpaths, with no skip mark.
