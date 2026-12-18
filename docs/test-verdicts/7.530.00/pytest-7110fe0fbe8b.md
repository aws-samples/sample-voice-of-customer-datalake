---
item: 7.530.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_the_prototypes_stage_resumes_across_invocations
digest: a27b6cb0812ba5e76d2a6d0228e88b62c944d612418425675a0f272762a4e387
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: ab80989d4
tree: 739adfa8932896736a58025e101c269a2d8b668b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

VBF-4 (7.557.00), a trust fix: a workspace's hard delete and its export found a pin form's pins
(`WS#{ws}#PINS#{form}`) only through its `FORM#pf_` row, which the forms page's delete removes while keeping the pins,
so the hard delete left them behind and the export left them out. Both now also walk the projects' prototype rows
(`prototype_row_form`, as the erasure does): the delete lists each form found either way once, before
`feedback_forms` and `projects` go; the export's `prototype_pins` gains a second stage over the live projects'
prototype rows, its carried cursor checked.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_the_prototypes_stage_resumes_across_invocations
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 39 tree (b00a9ee68), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The prototypes' stage drops its project walk's cursor after its first step. In the scratch tree:.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_export/entities.py b/voc-datalake/lambda/jobs/workspace_export/entities.py
--- a/voc-datalake/lambda/jobs/workspace_export/entities.py
+++ b/voc-datalake/lambda/jobs/workspace_export/entities.py
@@ -510,7 +510,7 @@
         if walk is None:
             return Page([], None)
         named, following = self.projects.prototype_forms(walk)
-        return Page([], {**here, 'walk': following, 'forms': sorted(set(named)), 'form': None, 'start': None})
+        return Page([], {**here, 'walk': None, 'forms': sorted(set(named)), 'form': None, 'start': None})
 
     # ── The counts check ────────────────────────────────────────────────────────────────────────────────────
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_handler.py F         [100%]
voc-datalake/lambda/jobs/workspace_export/test/test_handler.py:348: in test_the_prototypes_stage_resumes_across_invocations
E   AssertionError: [{'start': None}, {'form': 'pf_00000000000000a1', 'forms_start': {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#FEEDBACK_FOR...ne, 'forms_start': {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#FEEDBACK_FORM', 'sk': 'FORM#pf_hand_made'}, 'start': None}]
E   assert False
E    +  where False = any(<generator object test_the_prototypes_stage_resumes_across_invocations.<locals>.<genexpr> at 0xfc7bbe415fc0>)
FAILED voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_the_prototypes_stage_resumes_across_invocations
========================= 1 failed, 1 warning in 1.28s =========================
```

## Green

After `entities.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_handler.py .         [100%]
========================= 1 passed, 1 warning in 1.29s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_handler.py .         [100%]
========================= 1 passed, 1 warning in 1.27s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_handler.py .         [100%]
========================= 1 passed, 1 warning in 1.35s =========================
```

## Reasons

- **tests_item**: the prototypes' stage resumes across invocations and exports every such form's pins.
- **real_path**: the workspace export's own `prototype_pins` source (`lambda/jobs/workspace_export/entities.py`) and its handler, on moto, across invocations as the job runs them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8), for its own evaluator, voc-eval2: train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
