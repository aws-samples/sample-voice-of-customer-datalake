---
item: 7.618.00
test: voc-datalake/lambda/api/test/test_project_jobs_access.py::TestTheResearchFallbackReadsTheRoutesWindow::test_the_fallback_reads_the_stored_window[absent]
digest: 42a1a14f2fde11d68a5399db702f5ba67314420a83839697c5a0cfa38fa97667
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_project_jobs_access.py::TestTheResearchFallbackReadsTheRoutesWindow::test_the_fallback_reads_the_stored_window[absent]'
```



## Break

The fallback is given the body's own window, not the stored one.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1336,7 +1336,7 @@
         # The fallback is given the selection lists and the window the route checked and stored (the window bounded,
         # its default RESEARCH_FEEDBACK_DAYS), never the body's own, and keeps the window through its swap to the
         # project's saved filters (7.618.00): the fallback and the recorded job read one window.
-        stored = {key: research_config[key] for key in ('sources', 'categories', 'sentiments', 'days')}
+        stored = {key: research_config[key] for key in ('sources', 'categories', 'sentiments')}  # voc-eval break
         answer = run_research(
             project_id, {**body, **stored},
             category_scope=research_config[category_access.SCOPE_CONFIG_KEY], workspace=workspace,
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_jobs_access.py F               [100%]
voc-datalake/lambda/api/test/test_project_jobs_access.py:243: in test_the_fallback_reads_the_stored_window
E   AssertionError: assert (None, [Decimal('30')]) == (30, [30])
E     
E     At index 0 diff: None != 30
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_project_jobs_access.py::TestTheResearchFallbackReadsTheRoutesWindow::test_the_fallback_reads_the_stored_window[absent]
========================= 1 failed, 1 warning in 1.00s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_jobs_access.py .               [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_jobs_access.py .               [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_jobs_access.py .               [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

## Reasons

- **Tests the item.** The fallback reads the stored window.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the fallback is given the body's own window, not the stored one), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.618.00's (voc-mp-d's follow-ups, 12-19 23:40 to 12-20 04:27) at 0e0dec2a1 with 7.618.00's tree.
