---
item: 7.618.00
test: voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py::TestTheResearchJob::test_a_selection_that_is_no_list_of_strings_is_a_400_before_any_job[sources-web-sources must be a list of strings, got str]
digest: 70bfe2e4bc00cf6260ba9a99c4e16d6e5765b551819c59572a08bba6af7c2cd4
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py::TestTheResearchJob::test_a_selection_that_is_no_list_of_strings_is_a_400_before_any_job[sources-web-sources must be a list of strings, got str]'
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
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py:323: in test_a_selection_that_is_no_list_of_strings_is_a_400_before_any_job
E   AssertionError: assert (400, 'source...ngs, got str') == (400, 'source...ngs, got str')
E     
E     At index 1 diff: 'source must be a list of strings, got str' != 'sources must be a list of strings, got str'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py::TestTheResearchJob::test_a_selection_that_is_no_list_of_strings_is_a_400_before_any_job[sources-web-sources must be a list of strings, got str]
========================= 1 failed, 1 warning in 0.62s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py .  [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py .  [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py .  [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

## Reasons

- **Tests the item.** A selection that is no list of strings is a 400 before any job.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the research route's refusal of its sources names another field), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.618.00's (voc-mp-d's follow-ups, 12-19 23:40 to 12-20 04:27) at 0e0dec2a1 with 7.618.00's tree.
