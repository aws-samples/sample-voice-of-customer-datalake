---
item: 7.149.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_approval.py::test_a_run_waiting_at_its_approval_step_drafts_its_packs
digest: 7016b32d347d443b8d32c69b73677723dbc82f5d8adc416683270cd96b8c3239
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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

The draft reads an ended run's META only again (the `at_approval` fallback dropped).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/understand_end.py b/voc-datalake/lambda/engineering/runtime/understand_end.py
--- a/voc-datalake/lambda/engineering/runtime/understand_end.py
+++ b/voc-datalake/lambda/engineering/runtime/understand_end.py
@@ -364,8 +364,6 @@
 def _draft(run_id: str, *, client: Any, table: str, workspace: Any, store: PackStore,
            remaining_ms: Callable[[], int] | None, at_approval: bool = False) -> PackDrafts:
     meta = ended_meta(client, table, run_id)
-    if meta is None and at_approval:
-        meta = waiting_meta(client, table, run_id)
     if meta is None:
         return PackDrafts(NOT_ENDED)
     connection, commit = string_attr(meta, 'connection'), string_attr(meta, 'commit')
```

## Red

```
___________ test_a_run_waiting_at_its_approval_step_drafts_its_packs ___________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_approval.py:50: in test_a_run_waiting_at_its_approval_step_drafts_its_packs
    assert _draft_at_approval(world).outcome == DRAFTED
E   AssertionError: assert 'not_ended' == 'drafted'
E     
E     - drafted
E     + not_ended
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_approval.py::test_a_run_waiting_at_its_approval_step_drafts_its_packs
============================== 1 failed in 0.86s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_approval.py::test_a_run_waiting_at_its_approval_step_drafts_its_packs
============================== 1 passed in 0.89s ===============================
```

```
============================== 1 passed in 0.89s ===============================
```

```
============================== 1 passed in 0.89s ===============================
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
- **Re-recorded** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a): the test's file or a test file it imports from changed (7.216.00's new tests and helpers), which moved its digest; this test's body unchanged. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.149.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
