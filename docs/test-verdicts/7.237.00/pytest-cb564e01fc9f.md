---
item: 7.237.00
test: voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_the_research_fallback_reads_and_saves_in_the_workspace
digest: 662b96eb505086378eca49d4a90892607d82a25d5cf5dcc7a19a00b67e6db20b
verdict: ACCEPT
evaluator: voc-eval/228
author: voc-mp-e/author
sha: 1af767042
tree: 447d95b6ca3acc2046d0ba792c4a023ad7938c7a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Persona generation and research take their workspace (3h-S8, part 5b), with the seam on: the routes start a member's job in their workspace and name it in the work, check and read that workspace's feedback, refuse board requests there; the generator and the research steps read and write that workspace's keys only (the personas, their names to avoid, the replace and its audit, the report, the job status), make no avatars there yet, never read the boards, and ground on the deployment's memories only; NOT_YET is emptied for the slice.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_the_research_fallback_reads_and_saves_in_the_workspace
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

projects: `projects_table, project_id, 'research', build, now=now_dt, workspace=workspace,` hands on no workspace (`workspace=None`, the code before at that point).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -4216,7 +4216,7 @@
 
         logger.info(f"Saving research document, content size: {len(full_report)} chars, feedback items: {len(feedback_items)}")
         item = create_counted_project_child(
-            projects_table, project_id, 'research', build, now=now_dt, workspace=workspace,
+            projects_table, project_id, 'research', build, now=now_dt, workspace=None,
         )
 
     except Exception as e:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py F [100%]
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py:220: in test_the_research_fallback_reads_and_saves_in_the_workspace
E   AssertionError: {'success': False, 'error': 'Failed to run research. Please try again.'}
E   assert 500 == 200
FAILED voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_the_research_fallback_reads_and_saves_in_the_workspace
========================= 1 failed, 1 warning in 0.95s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The research fallback reads and saves in the workspace.
- **Real path.** The real routes (projects_handler's resolver), the real generator (`projects.generate_personas` through its job) and the real research steps, over the moto world of the workspace suites (two workspaces and the deployment, each with its own rows); only Bedrock, the image model and the state machine are the suites' stand-ins.
- **Not a tautology.** The expected keys, rows and answers are the test's literals over its own two workspaces and deployment, not values computed.
- **Fails on the break.** With the break (projects: `projects_table, project_id, 'research', build, now=now_dt, workspace=workspace,` hands on no workspace (`workspace=None`, the code before at that point)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
