---
item: 7.619.00
test: voc-datalake/lambda/api/test/test_project_assist_jobs.py::TestCheapRefusalsStaySynchronous::test_a_selection_that_is_no_checked_filters_is_400_and_starts_nothing[all-filters must be an object-documents/suggest-brief]
digest: 2eb62805ca3c9043ba87297f15098be5ab20c3a2c97b1b4e6759a0b3b7de32c0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: d127bfa7c
tree: b604a50a75e1d099a2d48661a789a48b64819aa7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_project_assist_jobs.py::TestCheapRefusalsStaySynchronous::test_a_selection_that_is_no_checked_filters_is_400_and_starts_nothing[all-filters must be an object-documents/suggest-brief]'
```



## Break

The feedback assists start a job on filters that are no object.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -5138,7 +5138,6 @@
     if validate is not None:
         validate(body)
     # The wizard's feedback selection, checked as a project's saved filters are (7.619.00): the work reads it.
-    projects.validated_project_filters(body.get('filters'))
     return _started_assist(project_id, job_type, {
         'project_id': project_id, 'body_json': json.dumps(body),
         category_access.SCOPE_CONFIG_KEY: _caller_category_scope(),
diff --git a/voc-datalake/lambda/shared/draft_intent.py b/voc-datalake/lambda/shared/draft_intent.py
--- a/voc-datalake/lambda/shared/draft_intent.py
+++ b/voc-datalake/lambda/shared/draft_intent.py
@@ -112,8 +112,6 @@
 
 def _validate_filters(body: dict) -> None:
     filters = body.get('filters')
-    if filters is not None and not isinstance(filters, dict):
-        raise ValidationError('filters must be an object')
 
 
 def validate_brief_body(body: object) -> None:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_assist_jobs.py F               [100%]
voc-datalake/lambda/api/test/test_project_assist_jobs.py:160: in test_a_selection_that_is_no_checked_filters_is_400_and_starts_nothing
E   AssertionError: assert (202, {'succe...': 'pending'}) == (400, {'succe...e an object'})
E     
E     At index 0 diff: 202 != 400
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_project_assist_jobs.py::TestCheapRefusalsStaySynchronous::test_a_selection_that_is_no_checked_filters_is_400_and_starts_nothing[all-filters must be an object-documents/suggest-brief]
========================= 1 failed, 1 warning in 0.67s =========================
```

## Green

After `projects_handler.py`, `draft_intent.py` were copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_assist_jobs.py .               [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_assist_jobs.py .               [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_assist_jobs.py .               [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

## Reasons

- **Tests the item.** A selection that is no checked filters is 400 and starts nothing.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the feedback assists start a job on filters that are no object), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's two hand-overs, 12-20 05:34 and 06:26) at d127bfa7c with 7.619.00's tree.
