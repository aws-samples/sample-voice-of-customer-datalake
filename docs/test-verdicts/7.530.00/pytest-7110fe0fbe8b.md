---
item: 7.530.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_the_prototypes_stage_resumes_across_invocations
digest: d582613ffd0e7605bcc0f6f603c6fd2312136ae09718cbf33f94c82a11a7664b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 227b080bbdb46ed9154653cc253ee8b0c3c85336
tree: fac0c80e267ff9cb2eb1fe5819f42eac0a97954d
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
@@ -647,6 +647,6 @@
         if walk is None:
             return Page([], None)
         named, following = self.projects.prototype_forms(walk)
-        return Page([], {**here, 'walk': following, 'forms': sorted(set(named)), 'form': None, 'start': None})
+        return Page([], {**here, 'walk': None, 'forms': sorted(set(named)), 'form': None, 'start': None})
 
     # ── The counts check ────────────────────────────────────────────────────────────────────────────────────
```

## Red

```
_____________ test_the_prototypes_stage_resumes_across_invocations _____________
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_handler.py:350: in test_the_prototypes_stage_resumes_across_invocations
    assert any(cursor.get('stage') == entities.PINS_FROM_PROTOTYPES and cursor.get('form') == UNLISTED_FORM
E   AssertionError: [{'start': None}, {'form': 'pf_00000000000000a1', 'forms_start': {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#FEEDBACK_FOR...ne, 'forms_start': {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#FEEDBACK_FORM', 'sk': 'FORM#pf_hand_made'}, 'start': None}]
E   assert False
E    +  where False = any(<generator object test_the_prototypes_stage_resumes_across_invocations.<locals>.<genexpr> at 0xfa94f283fca0>)
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_the_prototypes_stage_resumes_across_invocations
============================== 1 failed in 1.92s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_the_prototypes_stage_resumes_across_invocations
============================== 1 passed in 2.01s ===============================
```

```
============================== 1 passed in 2.03s ===============================
```

```
============================== 1 passed in 2.02s ===============================
```

## Reasons

- **tests_item**: the prototypes' stage resumes across invocations and exports every such form's pins.
- **real_path**: the workspace export's own `prototype_pins` source (`lambda/jobs/workspace_export/entities.py`) and its handler, on moto, across invocations as the job runs them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree fac0c80e at 227b080bbdb46ed9154653cc253ee8b0c3c85336 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 04:45 split of 7.614.00's first commit (227b080bb).
