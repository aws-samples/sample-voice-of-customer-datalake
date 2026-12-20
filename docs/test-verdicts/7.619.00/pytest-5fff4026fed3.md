---
item: 7.619.00
test: voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py::TestTheResearchJob::test_a_selection_that_is_no_list_of_strings_within_the_caps_is_a_400_before_any_job[sources-web-sources must be a list of strings, got str]
digest: e6d86d540391d5a73a6ef5bbec73daf60db1a52c5cbd1558cf307f474a3f2e8a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py::TestTheResearchJob::test_a_selection_that_is_no_list_of_strings_within_the_caps_is_a_400_before_any_job[sources-web-sources must be a list of strings, got str]'
```



## Break

The research route's refusal of its sources names another field.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1290,7 +1290,7 @@
         'question': body.get('question', 'What are the main customer pain points?'),
         'title': body.get('title', ''),
         # Each a list of strings, absent or null read as all, else a 400 before any job (7.618.00).
-        'sources': validate_string_list(body.get('sources'), 'sources'),
+        'sources': validate_string_list(body.get('sources'), 'source'),  # voc-eval break
         'categories': validate_string_list(body.get('categories'), 'categories'),
         'sentiments': validate_string_list(body.get('sentiments'), 'sentiments'),
         # A bool, a negative, digits past six or no whole number is a 400; a window is bounded and stored (7.617.00,
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py F  [100%]
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py:324: in test_a_selection_that_is_no_list_of_strings_within_the_caps_is_a_400_before_any_job
E   AssertionError: assert (400, 'source...ngs, got str') == (400, 'source...ngs, got str')
E     
E     At index 1 diff: 'source must be a list of strings, got str' != 'sources must be a list of strings, got str'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py::TestTheResearchJob::test_a_selection_that_is_no_list_of_strings_within_the_caps_is_a_400_before_any_job[sources-web-sources must be a list of strings, got str]
========================= 1 failed, 1 warning in 0.61s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py .  [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py .  [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py .  [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

## Reasons

- **Tests the item.** A selection that is no list of strings within the caps is a 400 before any job.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the research route's refusal of its sources names another field), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's two hand-overs, 12-20 05:34 and 06:26) at d127bfa7c with 7.619.00's tree.
