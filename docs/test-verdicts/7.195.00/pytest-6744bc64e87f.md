---
item: 7.195.00
test: voc-datalake/lambda/api/test/test_assists_workspace.py::test_a_workspaces_assist_names_categories_by_its_own_labels[brief]
digest: 3b5fc3f51cc65723d8849c234b520e3e0c9b3dd1a3454f89bf613b61a2a32a9e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The three feedback assists (PR/FAQ autofill, a document's brief, research questions) take their workspace (3h-S8 part
2), behind the projects seam. With `RESOLVE` on, a member's assist:
- starts its job in their workspace;
- reads that workspace's project, feedback (its date, category and channel partitions), labels and product context;
- carries their category scope;
- completes in the worker in that workspace.

With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_assists_workspace.py::test_a_workspaces_assist_names_categories_by_its_own_labels[brief]'
```

A re-evaluation after the carry: 7.145.00 was accepted on 6f8c7adfb and carried onto 7.194.00 as 7.195.00. The test's
digest moved because its file's import chain changed at the new base (test_jobs_workspace.py and
test_product_routes_workspace.py, 7.194.00's). The command was run on a scratch tree at b25731f33 whose
`voc-datalake/lambda` was made equal to the carried staged tree (`diff -rq` empty, caches aside). `-c`, `--rootdir` and
the node id point into that tree (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

The brief's (and the research questions') prompt labels read from the deployment's configuration.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -394,7 +394,7 @@
     """A single-call assist's sampled feedback as prompt text, its statistics, the product context and how many
     reviews were sampled, all read in ``workspace`` (the document brief's and the research questions'; 3h-S8)."""
     feedback_items = get_scoped_feedback_context(filters, limit, category_scope, workspace=workspace)
-    labels = load_prompt_labels(workspace=workspace)
+    labels = load_prompt_labels(workspace=None)
     feedback_context = format_feedback_for_llm(feedback_items, labels)
     feedback_stats = get_feedback_statistics(feedback_items, labels) if feedback_items else "(no feedback yet)"
     product_context = _product_context_or_placeholder(project_id, workspace=workspace)
```

## Red

```
______ test_a_workspaces_assist_names_categories_by_its_own_labels[brief] ______
<scratch>/voc-datalake/lambda/api/test/test_assists_workspace.py:190: in test_a_workspaces_assist_names_categories_by_its_own_labels
    assert [label for label in ('Alderbrook', 'Bramblewood', 'Deployment') if f'{label} Deliveries' in prompt] == \
E   AssertionError: assert ['Deployment'] == ['Alderbrook']
E     
E     At index 0 diff: 'Deployment' != 'Alderbrook'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_assists_workspace.py::test_a_workspaces_assist_names_categories_by_its_own_labels[brief]
============================== 1 failed in 2.33s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_assists_workspace.py::test_a_workspaces_assist_names_categories_by_its_own_labels[brief]
============================== 1 passed in 2.24s ===============================
```

```
============================== 1 passed in 2.25s ===============================
```

```
============================== 1 passed in 2.27s ===============================
```

## Reasons

- **tests_item**: each scope labels `delivery` in its own categories configuration. A's brief names it by A's label
  only.
- **real_path**: the registered work runs the real brief, `load_prompt_labels` and the configuration reads over moto's
  tables. The model is the one recorder.
- **fails_on_break**: with the deployment's labels, the prompt names the deployment's label, red at its own assertion.
- **not_tautology**: the labels are the test's literals, distinct per scope.
- **stable_3x**: three green runs, with no sleep.
- **runs_in_gate**: a parametrized module-level `test_` function in `api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.195.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
