---
item: 7.620.00
test: voc-datalake/lambda/api/test/test_projects_ai_assists.py::TestAnAssistsSelectionIsChecked::test_a_falsy_wizard_selection_that_is_no_object_is_refused_before_the_read[sent0-autofill_prfaq_questions]
digest: d72392aba70243212006941cc6ea5401b7ed95b92cfcc127952b738b2bc6ea1d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: f4e0c9ce3
tree: b8f070d43c753a7af2898e05808b7bf7613ad676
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_projects_ai_assists.py::TestAnAssistsSelectionIsChecked::test_a_falsy_wizard_selection_that_is_no_object_is_refused_before_the_read[sent0-autofill_prfaq_questions]'
```



## Break

`or` made `and` (line 1001).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -998,7 +998,7 @@
     """A feedback assist's selection: the project's saved filters (``saved_project_filters``) when the wizard sends
     none (absent, null or ``{}``), else the wizard's, checked (at the route, and here again for a job queued before
     7.619.00): a falsy value that is no object (``[]``, ``''``, ``0``) is refused, never read as none (7.620.00)."""
-    wizards = (body or {}).get('filters')
+    wizards = (body and {}).get('filters')
     if wizards is None or wizards == {}:
         return saved_project_filters(project.get('filters', {}))
     return validated_project_filters(wizards)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_ai_assists.py F               [100%]
voc-datalake/lambda/api/test/test_projects_ai_assists.py:302: in test_a_falsy_wizard_selection_that_is_no_object_is_refused_before_the_read
E   Failed: DID NOT RAISE ValidationError
FAILED voc-datalake/lambda/api/test/test_projects_ai_assists.py::TestAnAssistsSelectionIsChecked::test_a_falsy_wizard_selection_that_is_no_object_is_refused_before_the_read[sent0-autofill_prfaq_questions]
========================= 1 failed, 1 warning in 0.85s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_ai_assists.py .               [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_ai_assists.py .               [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_ai_assists.py .               [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

## Reasons

- **Tests the item.** A falsy wizard selection that is no object is refused before the read.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`or` made `and` (line 1001)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.620.00's (voc-mp-d's hand-overs, 12-20 12:48 to 18:37) at f4e0c9ce3 with 7.620.00's tree.
