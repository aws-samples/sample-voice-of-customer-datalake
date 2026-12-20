---
item: 7.618.00
test: voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py::TestRunResearch::test_without_body_filters_the_project_filters_are_used_with_the_requests_window
digest: 1eddc493d8e9d590eaa2fdaf77f16ed5b0f45430c180c7b85e79cb461355dbbb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 0e0dec2a1
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py::TestRunResearch::test_without_body_filters_the_project_filters_are_used_with_the_requests_window
```



## Break

'project' made 'voc-eval' (line 4353).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -4350,7 +4350,7 @@
     # If no filters provided, use project defaults, but never their window: the request's (the route's stored one) is
     # kept, as the Step Functions path reads it (7.618.00); date_basis is the request's either way.
     if not any([filters['sources'], filters['categories'], filters['sentiments']]):
-        filters = {**project_data.get('project', {}).get('filters', filters), 'days': filters['days']}
+        filters = {**project_data.get('voc-eval', {}).get('filters', filters), 'days': filters['days']}
     filters = {**filters, 'date_basis': date_basis}
 
     # Get feedback for research - this is the PRIMARY data source
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py F       [100%]
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py:652: in test_without_body_filters_the_project_filters_are_used_with_the_requests_window
E   AssertionError: expected call not found.
E   Expected: get_scoped_feedback_context({'sources': ['app'], 'days': 90, 'date_basis': 'imported'}, 100, None, workspace=None)
E     Actual: get_scoped_feedback_context({'sources': [], 'categories': [], 'sentiments': [], 'days': 90, 'date_basis': 'imported'}, 100, None, workspace=None)
E   
E   pytest introspection follows:
E   
E   Args:
E   assert ({'sources': ....}, 100, None) == ({'sources': ...'}, 100, None)
E     
E     At index 0 diff: {'sources': [], 'categories': [], 'sentiments': [], 'days': 90, 'date_basis': 'imported'} != {'sources': ['app'], 'days': 90, 'date_basis': 'imported'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py::TestRunResearch::test_without_body_filters_the_project_filters_are_used_with_the_requests_window
========================= 1 failed, 1 warning in 0.58s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py .       [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py .       [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py .       [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

## Reasons

- **Tests the item.** Without body filters the project filters are used with the requests window.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('project' made 'voc-eval' (line 4353)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.618.00's (voc-mp-d's follow-ups, 12-19 23:40 to 12-20 04:27) at 0e0dec2a1 with 7.618.00's tree.
