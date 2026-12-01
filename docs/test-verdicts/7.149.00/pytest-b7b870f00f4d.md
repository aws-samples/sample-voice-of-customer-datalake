---
item: 7.149.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_approval.py::test_a_run_waiting_at_its_approval_step_drafts_its_packs
digest: c8117309d58d9675e24ac3bf9c8dae364560d697e8925f2015cc994feb8f1e34
verdict: ACCEPT
evaluator: voc-eval/121
author: voc-mp-b/author
sha: 67141373a
tree: e02d94eddff464e512deaa74b05228e84aa02d39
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
@@ -221,8 +221,6 @@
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
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_approval.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_approval.py:50: in test_a_run_waiting_at_its_approval_step_drafts_its_packs
E   AssertionError: assert 'not_ended' == 'drafted'
E     
E     - drafted
E     + not_ended
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_approval.py::test_a_run_waiting_at_its_approval_step_drafts_its_packs
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `understand_end.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_approval.py . [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_approval.py . [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_approval.py . [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: a run waiting at `flow:approval` is drafted (outcome `drafted`) and its once-per-run row is
  written. That is the approver getting a draft.
- **real_path**: the real `understand_end.draft_pack` with `at_approval`, over moto's table and bucket. The AWS store
  is the only fake.
- **fails_on_break**: reading an ended META only answers `not_ended`. That is red at its own assertion.
- **not_tautology**: the expected outcome is a literal.
- **stable_3x**: three green runs, 1 passed each, with no clock or sleep.
- **runs_in_gate**: a module-level `test_` function under the testpaths, with no skip mark.
- **Judged again** by voc-eval/110 on tree 0ef22bd8 (the shared run_waiting.mark_waiting helper, for jscpd, moved this test's digest; no assertion changed): the same behaviour break; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a): the test's file or a test file it imports from changed (7.216.00's new tests and helpers), which moved its digest; this test's body unchanged. The Break, Red and Green above are this run's.
