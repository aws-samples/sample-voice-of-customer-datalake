---
item: 7.288.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py::test_a_write_refused_for_what_no_retry_fixes_does_not_hold_the_finish
digest: ee1c75ce9317d1018b18491ce49b424a64df12bb832ea10404e3ebbdd4bfc9a2
verdict: ACCEPT
evaluator: voc-eval/210
author: voc-mp-b/author
sha: d3b11c956
tree: fee474669d6476e4d0d39284e88cee2881c93a73
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Mac's bug B (its b- check of 7.279.00), fixed: a mapper's finish is refused while its last write_notes' notes were refused and none were written since (a refusal no retry fixes never holds it); one leading `/` on a cited path is read as the checkout's when the rest is a file the checkout holds (two, or an absolute path it does not hold, refused as before); a fanned-out package no mapper wrote notes for is named on the run's page beside its approval, only while the run still waits at that step, at most ten and how many more, once, within its bound, never over a detail written meanwhile.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py::test_a_write_refused_for_what_no_retry_fixes_does_not_hold_the_finish
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at d3b11c956, the carry's base.

## Break

Any refused write (the outputs' cap, a shard written already) holds the finish.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
--- a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
@@ -653,6 +653,7 @@
         rows, body = checked_notes(context, arguments, package)
         # (a mapper typing another package than its task's is overridden, and its task's progress says so)
         mislabelled = bool(context.brief.shard) and typed.rstrip('/') not in ('', package)
+        context.notes_refused = 'the write was refused'
         written = record(key, body, f'{len(rows)} notes under {package}, not under {typed[:80]!r} as given'
                          if mislabelled else f'{len(rows)} notes')
         context.notes_refused = ''   # (notes written: a refusal before is past)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py:173: in test_a_write_refused_for_what_no_retry_fixes_does_not_hold_the_finish
E   AssertionError: assert not True
E    +  where True = ToolResult(text='finish refused: your last write_notes was refused and no notes were written since that refusal: the w... was refused Fix that, call write_notes again, then finish.', error=True, finished=None, checkpoint=None, paused=False).error
E    +    where ToolResult(text='finish refused: your last write_notes was refused and no notes were written since that refusal: the w... was refused Fix that, call write_notes again, then finish.', error=True, finished=None, checkpoint=None, paused=False) = _finish(World(session=AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task...56/test_a_wr
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py::test_a_write_refused_for_what_no_retry_fixes_does_not_hold_the_finish
========================= 1 failed, 1 warning in 0.25s =========================
```

## Green

After `role_tools.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py . [100%]
========================= 1 passed, 1 warning in 0.21s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A write refused for what no retry fixes does not hold the finish.
- **Real path.** The real harness tools (`runtime/harness/role_tools.py` write_notes, `tools.py` finish) over the suite's checkout, and the run's end (`runtime/understand_end.py`) over moto's runs table; nothing of the rule under test mocked.
- **Not a tautology.** The expected refusals, citations and page details are the test's literals, not values computed.
- **Fails on the break.** With the break (any refused write (the outputs' cap, a shard written already) holds the finish), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/210 on voc-lead's carry of voc-mp-b's db6b9d868 as 7.288.00 (tree fee47466, at d3b11c956), the first record of this test: the Break, Red and Green above are this run's.
