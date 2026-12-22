---
item: 7.618.00
test: voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py::TestRunResearch::test_without_body_filters_the_project_filters_are_used_with_the_requests_window
digest: 4931a014ab04946c3e7cfccdf7941c42d4f87b51a7d3bd9c5a922202e0345c38
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 30e8fe5f7
tree: fd23de09fae26c5de7f37d2dd441d35c627b713e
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

'days' made 'voc-eval' (line 4398).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -4402,7 +4402,7 @@
     # are checked as a save checks them (saved_project_filters, 7.619.00).
     if not any([filters['sources'], filters['categories'], filters['sentiments']]):
         saved = saved_project_filters(project_data.get('project', {}).get('filters', filters))
-        filters = {**saved, 'days': filters['days']}
+        filters = {**saved, 'voc-eval': filters['days']}
     filters = {**filters, 'date_basis': date_basis}
 
     # Get feedback for research - this is the PRIMARY data source
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py F       [100%]
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py:670: in test_without_body_filters_the_project_filters_are_used_with_the_requests_window
E   AssertionError: expected call not found.
E   Expected: get_scoped_feedback_context({'sources': ['app'], 'days': 90, 'date_basis': 'imported'}, 100, None, workspace=None)
E     Actual: get_scoped_feedback_context({'sources': ['app'], 'days': 7, 'voc-eval': 90, 'date_basis': 'imported'}, 100, None, workspace=None)
E   
E   pytest introspection follows:
E   
E   Args:
E   assert ({'sources': ...'}, 100, None) == ({'sources': ...'}, 100, None)
E     
E     At index 0 diff: {'sources': ['app'], 'days': 7, 'voc-eval': 90, 'date_basis': 'imported'} != {'sources': ['app'], 'days': 90, 'date_basis': 'imported'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py::TestRunResearch::test_without_body_filters_the_project_filters_are_used_with_the_requests_window
========================= 1 failed, 1 warning in 0.83s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py .       [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py .       [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py .       [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

## Reasons

- **Tests the item.** Without body filters the project filters are used with the requests window.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('project' made 'voc-eval' (line 4353)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.618.00's (voc-mp-d's follow-ups, 12-19 23:40 to 12-20 04:27) at 0e0dec2a1 with 7.618.00's tree.
- **Judged again** by voc-eval/248 at d127bfa7c with 7.619.00's tree: voc-mp-d's 7.619.00 hand-over rewrote the research fallback's swap, so the record's rule is broken where the code now stands (a single-line mutant of it).
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00 (at d127bfa7c, tree b604a50a): train 7.619.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00 (at d127bfa7c, tree b604a50a): train 7.619.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.620.00 (at f4e0c9ce3, tree b8f070d4): train 7.620.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.627.00 (at 30e8fe5f7, tree fd23de09): train 7.627.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
