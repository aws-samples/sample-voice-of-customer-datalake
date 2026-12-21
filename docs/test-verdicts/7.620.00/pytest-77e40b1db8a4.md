---
item: 7.620.00
test: voc-datalake/lambda/api/test/test_projects_ai_assists.py::TestAnAssistsSelectionIsChecked::test_empty_wizard_filters_read_the_projects_saved_ones[sent0-autofill_prfaq_questions]
digest: 631a11fa75958feb05783320e4f0d652b5f7e337c7d765ef4400d795c111a720
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 70aceb5cd
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A PR/FAQ's and PRD's own feedback lists are capped and checked wherever they are written and read, an AI-draft assist refuses a filters value that is no object, and no unit test sends a request to AW…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_projects_ai_assists.py::TestAnAssistsSelectionIsChecked::test_empty_wizard_filters_read_the_projects_saved_ones[sent0-autofill_prfaq_questions]'
```



## Break

`or` made `and` (line 1002).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -999,7 +999,7 @@
     none (absent, null or ``{}``), else the wizard's, checked (at the route, and here again for a job queued before
     7.619.00): a falsy value that is no object (``[]``, ``''``, ``0``) is refused, never read as none (7.620.00)."""
     wizards = (body or {}).get('filters')
-    if wizards is None or wizards == {}:
+    if wizards is None and wizards == {}:
         return saved_project_filters(project.get('filters', {}))
     return validated_project_filters(wizards)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_ai_assists.py F               [100%]
voc-datalake/lambda/api/test/test_projects_ai_assists.py:292: in test_empty_wizard_filters_read_the_projects_saved_ones
E   AssertionError: assert {} == {'categories'...], 'days': 30}
E     
E     Right contains 2 more items:
E     {'categories': ['billing'], 'days': 30}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_projects_ai_assists.py::TestAnAssistsSelectionIsChecked::test_empty_wizard_filters_read_the_projects_saved_ones[sent0-autofill_prfaq_questions]
========================= 1 failed, 1 warning in 0.83s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_ai_assists.py .               [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_ai_assists.py .               [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_ai_assists.py .               [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

## Reasons

- **Tests the item.** Empty wizard filters read the projects saved ones.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`or` made `and` (line 1002)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.620.00's (voc-mp-d's hand-overs, 12-20 12:48 to 18:37) at f4e0c9ce3 with 7.620.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
