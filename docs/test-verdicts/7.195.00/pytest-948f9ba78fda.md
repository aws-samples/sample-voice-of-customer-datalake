---
item: 7.195.00
test: voc-datalake/lambda/api/test/test_assists_workspace.py::test_a_workspaces_assist_prompts_with_its_own_feedback_and_product_context_only[autofill]
digest: 97cc680d1dfdc4a4d75a09e974a9e07dbfce48f6dcc83991843f1c759d85741f
verdict: ACCEPT
evaluator: voc-eval/228
author: voc-mp-d/author
sha: 1af767042
tree: 447d95b6ca3acc2046d0ba792c4a023ad7938c7a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_assists_workspace.py::test_a_workspaces_assist_prompts_with_its_own_feedback_and_product_context_only[autofill]'
```

A re-evaluation after the carry: 7.145.00 was accepted on 6f8c7adfb and carried onto 7.194.00 as 7.195.00. The test's
digest moved because its file's import chain changed at the new base (test_jobs_workspace.py and
test_product_routes_workspace.py, 7.194.00's). The command was run on a scratch tree at b25731f33 whose
`voc-datalake/lambda` was made equal to the carried staged tree (`diff -rq` empty, caches aside). `-c`, `--rootdir` and
the node id point into that tree (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

The PR/FAQ autofill samples the deployment's feedback whatever its workspace.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -3007,7 +3007,7 @@
     # The wizard's selected feedback when it sends one, else the project's saved filters.
     filters = (body or {}).get('filters') or project_data.get('project', {}).get('filters', {})
 
-    feedback_items = get_scoped_feedback_context(filters, FEEDBACK_LIMIT_AUTOFILL, category_scope, workspace=workspace)
+    feedback_items = get_scoped_feedback_context(filters, FEEDBACK_LIMIT_AUTOFILL, category_scope, workspace=None)
     labels = load_prompt_labels(workspace=workspace)
     feedback_context = format_feedback_for_llm(feedback_items, labels)
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_assists_workspace.py F                 [100%]
voc-datalake/lambda/api/test/test_assists_workspace.py:163: in test_a_workspaces_assist_prompts_with_its_own_feedback_and_product_context_only
E   assert (False, True) == (True, True)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_assists_workspace.py::test_a_workspaces_assist_prompts_with_its_own_feedback_and_product_context_only[autofill]
========================= 1 failed, 1 warning in 0.96s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_assists_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_assists_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_assists_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: the worker's autofill run in A asks the model with A's review and A's product source text. B's and
  the deployment's are never in the prompt.
- **real_path**: the registered work (`ASSIST_WORK`, `per_workspace` and `in_scope` asserted) runs the real
  `autofill_prfaq_questions` and the feedback sampler over moto's tables. The model is the one recorder (the Bedrock
  edge).
- **fails_on_break**: with the deployment's feedback sampled, A's review is missing from the prompt, red at its own
  assertion.
- **not_tautology**: the expected phrases are the fixture's literals, distinct per scope.
- **stable_3x**: three green runs. The fixture's day is today's, read once, with no sleep.
- **runs_in_gate**: a parametrized module-level `test_` function in `api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
