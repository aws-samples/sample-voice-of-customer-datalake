---
item: 7.618.00
test: voc-datalake/lambda/research/test/test_research_step_handler_mutation.py::TestStepInitializeChecksTheSelection::test_a_selection_that_is_no_list_of_strings_fails_before_the_read[sources-web-sources must be a list of strings, got str]
digest: ad212cb020c378fe7e7b83dba15c14521e5f7793bdd4b5c4e74524a54005a466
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/research/test/test_research_step_handler_mutation.py::TestStepInitializeChecksTheSelection::test_a_selection_that_is_no_list_of_strings_fails_before_the_read[sources-web-sources must be a list of strings, got str]'
```



## Break

The research step takes the execution's sources unchecked.

```diff
diff --git a/voc-datalake/lambda/research/research_step_handler.py b/voc-datalake/lambda/research/research_step_handler.py
--- a/voc-datalake/lambda/research/research_step_handler.py
+++ b/voc-datalake/lambda/research/research_step_handler.py
@@ -493,7 +493,7 @@
     filters = {
         # Each a list of strings (absent or null all), else the run fails here, before any paid step (7.618.00): the
         # execution input is unchecked, as date_basis's note says.
-        'sources': validate_string_list(config.get('sources'), 'sources'),
+        'sources': config.get('sources') or [],  # voc-eval break
         'categories': validate_string_list(config.get('categories'), 'categories'),
         'sentiments': validate_string_list(config.get('sentiments'), 'sentiments'),
         'days': config.get('days', RESEARCH_FEEDBACK_DAYS),
```

## Red

```
collected 1 item
voc-datalake/lambda/research/test/test_research_step_handler_mutation.py F [100%]
voc-datalake/lambda/research/test/test_research_step_handler_mutation.py:484: in test_a_selection_that_is_no_list_of_strings_fails_before_the_read
E   Failed: DID NOT RAISE ValidationError
FAILED voc-datalake/lambda/research/test/test_research_step_handler_mutation.py::TestStepInitializeChecksTheSelection::test_a_selection_that_is_no_list_of_strings_fails_before_the_read[sources-web-sources must be a list of strings, got str]
========================= 1 failed, 1 warning in 0.66s =========================
```

## Green

After `research_step_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/research/test/test_research_step_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/research/test/test_research_step_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/research/test/test_research_step_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

## Reasons

- **Tests the item.** A selection that is no list of strings fails before the read.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the research step takes the execution's sources unchecked), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.618.00's (voc-mp-d's follow-ups, 12-19 23:40 to 12-20 04:27) at 0e0dec2a1 with 7.618.00's tree.
