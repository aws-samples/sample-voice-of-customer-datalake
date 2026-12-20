---
item: 7.619.00
test: voc-datalake/lambda/api/test/test_projects_ai_assists.py::TestAnAssistsSelectionIsChecked::test_empty_wizard_filters_read_the_projects_saved_ones[autofill_prfaq_questions]
digest: 5c6dbd9a6361523e645ac1e557de5e69ff7e0b8d182cff8589a450d325f30fe1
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_projects_ai_assists.py::TestAnAssistsSelectionIsChecked::test_empty_wizard_filters_read_the_projects_saved_ones[autofill_prfaq_questions]'
```



## Break

'filters' made 'voc-eval' (line 1003).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1000,7 +1000,7 @@
     wizards = (body or {}).get('filters')
     if wizards:
         return validated_project_filters(wizards)
-    return saved_project_filters(project.get('filters', {}))
+    return saved_project_filters(project.get('voc-eval', {}))
 
 
 #: Filter fields whose values are small scalars a log line may carry as-is.
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_ai_assists.py F               [100%]
voc-datalake/lambda/api/test/test_projects_ai_assists.py:286: in test_empty_wizard_filters_read_the_projects_saved_ones
E   AssertionError: assert {} == {'categories'...], 'days': 30}
E     
E     Right contains 2 more items:
E     {'categories': ['billing'], 'days': 30}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_projects_ai_assists.py::TestAnAssistsSelectionIsChecked::test_empty_wizard_filters_read_the_projects_saved_ones[autofill_prfaq_questions]
========================= 1 failed, 1 warning in 0.55s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_ai_assists.py .               [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_ai_assists.py .               [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_ai_assists.py .               [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

## Reasons

- **Tests the item.** Empty wizard filters read the projects saved ones.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('filters' made 'voc-eval' (line 1003)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's two hand-overs, 12-20 05:34 and 06:26) at d127bfa7c with 7.619.00's tree.
