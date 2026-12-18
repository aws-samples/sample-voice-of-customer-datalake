---
item: 7.288.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py::test_two_leading_slashes_are_still_refused
digest: 6e1d2dae15b03fe6edc330347a4706c8187cf74d4f7e6b25214f8d1e66c1b286
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-b/author
sha: 2038bc33e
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

The Mac's bug B (its b- check of 7.279.00), fixed: a mapper's finish is refused while its last write_notes' notes were refused and none were written since (a refusal no retry fixes never holds it); one leading `/` on a cited path is read as the checkout's when the rest is a file the checkout holds (two, or an absolute path it does not hold, refused as before); a fanned-out package no mapper wrote notes for is named on the run's page beside its approval, only while the run still waits at that step, at most ten and how many more, once, within its bound, never over a detail written meanwhile.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py::test_two_leading_slashes_are_still_refused
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at d3b11c956, the carry's base.

## Break

Every leading `/` is taken off, not one (`//path` read as the checkout's).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
--- a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
@@ -215,8 +215,8 @@
     is wrong with them, "relative" among it)."""
     if not citation.startswith('/'):
         return citation
-    span = cited_span(citation[1:])
-    return citation[1:] if span is not None and is_cited_path(span[0]) and is_file(span[0]) else citation
+    span = cited_span(citation.lstrip('/'))
+    return citation.lstrip('/') if span is not None and is_cited_path(span[0]) and is_file(span[0]) else citation
 
 
 def _note(item: Mapping[str, Any], package: str) -> dict[str, Any]:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py:86: in test_two_leading_slashes_are_still_refused
E   assert False
E    +  where False = ToolResult(text='{"key": "ws/default/runs/01JD3R4NZXQ7Y2W8K4M6P9T0AB/fixer-1/commits/cccccccccccccccccccccccccccccccccccccccc/calculator/attempt-1/files-1.jsonl"}', error=False, finished=None, checkpoint=None, paused=False).error
E    +    where ToolResult(text='{"key": "ws/default/runs/01JD3R4NZXQ7Y2W8K4M6P9T0AB/fixer-1/commits/cccccccccccccccccccccccccccccccccccccccc/calculator/attempt-1/files-1.jsonl"}', error=False, finished=None, checkpoint=None, paused=False) = _write(World(session=AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task...leading_slashes_are_s0/repo', 
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py::test_two_leading_slashes_are_still_refused
========================= 1 failed, 1 warning in 0.19s =========================
```

## Green

After `role_tools.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

## Reasons

- **Tests the item.** Two leading slashes are still refused.
- **Real path.** The real harness tools (`runtime/harness/role_tools.py` write_notes, `tools.py` finish) over the suite's checkout, and the run's end (`runtime/understand_end.py`) over moto's runs table; nothing of the rule under test mocked.
- **Not a tautology.** The expected refusals, citations and page details are the test's literals, not values computed.
- **Fails on the break.** With the break (every leading `/` is taken off, not one (`//path` read as the checkout's)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/210 on voc-lead's carry of voc-mp-b's db6b9d868 as 7.288.00 (tree fee47466, at d3b11c956), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.288.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
