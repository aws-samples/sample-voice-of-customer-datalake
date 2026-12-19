---
item: 7.617.00
test: voc-datalake/lambda/api/test/test_project_jobs_access.py::TestAWindowThatIsNoNumberIsA400BeforeAnyRead::test_answers_400_and_starts_nothing[research-a-bool]
digest: ba4d755b7caf3c2a11f0cecc284959102c070396d8f404f246780f30b672f6b9
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_project_jobs_access.py::TestAWindowThatIsNoNumberIsA400BeforeAnyRead::test_answers_400_and_starts_nothing[research-a-bool]'
```



## Break

The research route reads a bool window as 1 day.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1275,7 +1275,7 @@
         'categories': body.get('categories', []),
         'sentiments': body.get('sentiments', []),
         # A bool or a non-number is a 400; a number is bounded and stored (7.617.00).
-        'days': validate_requested_days(body.get('days'), default=30),
+        'days': validate_requested_days(1 if body.get('days') is True else body.get('days'), default=30),  # voc-eval break
         'date_basis': validate_date_basis(body.get('date_basis')),
         'selected_persona_ids': body.get('selected_persona_ids', []),
         'selected_document_ids': body.get('selected_document_ids', []),
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_jobs_access.py F               [100%]
voc-datalake/lambda/api/test/test_project_jobs_access.py:223: in test_answers_400_and_starts_nothing
E   AssertionError: assert (200, {'succe...arted.', ...}) == (400, {'succe...= all time)'})
E     
E     At index 0 diff: 200 != 400
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_project_jobs_access.py::TestAWindowThatIsNoNumberIsA400BeforeAnyRead::test_answers_400_and_starts_nothing[research-a-bool]
========================= 1 failed, 1 warning in 0.72s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_jobs_access.py .               [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_jobs_access.py .               [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_jobs_access.py .               [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

## Reasons

- **Tests the item.** Answers 400 and starts nothing.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the research route reads a bool window as 1 day), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-d's follow-ups, 12-19 21:13) at 243444ff4 with 7.617.00's tree.
