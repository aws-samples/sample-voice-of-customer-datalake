---
item: 7.618.00
test: voc-datalake/lambda/research/test/test_research_step_handler_mutation.py::TestStepSave::test_a_null_selection_reads_all_in_the_report
digest: d1f9be6d62fe8fe0a5f3fc39156bdd1709ceee37e60501e958c43c635d429db2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/research/test/test_research_step_handler_mutation.py::TestStepSave::test_a_null_selection_reads_all_in_the_report
```



## Break

`or` made `and` (line 751).

```diff
diff --git a/voc-datalake/lambda/research/research_step_handler.py b/voc-datalake/lambda/research/research_step_handler.py
--- a/voc-datalake/lambda/research/research_step_handler.py
+++ b/voc-datalake/lambda/research/research_step_handler.py
@@ -748,7 +748,7 @@
     # The copies step_initialize builds its filters from: research_config's top level, never the request body's own
     # under 'filters' (7.618.00). Categories are the requested ones; the read also narrows them by the starter's scope.
     # Checked as step_initialize checks them, so a null reads All here as it read all there.
-    sources, categories, sentiments = (', '.join(validate_string_list(config.get(key), key)) or 'All'
+    sources, categories, sentiments = (', '.join(validate_string_list(config.get(key), key)) and 'All'
                                        for key in ('sources', 'categories', 'sentiments'))
     days = config.get('days', RESEARCH_FEEDBACK_DAYS)
     # The basis step_initialize actually queried with (#258) — re-validated, as
```

## Red

```
collected 1 item
voc-datalake/lambda/research/test/test_research_step_handler_mutation.py F [100%]
voc-datalake/lambda/research/test/test_research_step_handler_mutation.py:664: in test_a_null_selection_reads_all_in_the_report
E   AssertionError: assert '**Filters:** Sources: All | Categories: All | Sentiments: All |' in '# Research Report: Research\n\n**Generated:** 2026-03-04\n**Feedback Analyzed:** 4 items\n**Filters:** Sources:  | Ca...y & Key Findings\n\nSYN\n\n---\n\n## Detailed Analysis\n\nANA\n\n---\n\n## Validation & Confidence Assessment\n\nVAL\n'
FAILED voc-datalake/lambda/research/test/test_research_step_handler_mutation.py::TestStepSave::test_a_null_selection_reads_all_in_the_report
========================= 1 failed, 1 warning in 0.35s =========================
```

## Green

After `research_step_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/research/test/test_research_step_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.30s =========================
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

- **Tests the item.** A null selection reads all in the report.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`or` made `and` (line 751)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.618.00's (voc-mp-d's follow-ups, 12-19 23:40 to 12-20 04:27) at 0e0dec2a1 with 7.618.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.618.00-2 (at 0923098b3, tree 85788b6a): train 7.618.00-2 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00 (at d127bfa7c, tree b604a50a): train 7.619.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
