---
item: 7.237.00
test: voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_the_research_fallback_reads_and_saves_in_the_workspace
digest: a47574ed940931f7b69fa5d89504d125e6062bac8ddd8f18b335cd3fc1912b9e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
@@ -4348,7 +4348,7 @@
 
         logger.info(f"Saving research document, content size: {len(full_report)} chars, feedback items: {len(feedback_items)}")
         item = create_counted_project_child(
-            projects_table, project_id, 'research', build, now=now_dt, workspace=workspace,
+            projects_table, project_id, 'research', build, now=now_dt, workspace=None,
         )
 
     except Exception as e:
```

## Red

```
_________ test_the_research_fallback_reads_and_saves_in_the_workspace __________
<scratch>/voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py:220: in test_the_research_fallback_reads_and_saves_in_the_workspace
    assert status == 200, answer
E   AssertionError: {'success': False, 'error': 'Failed to run research. Please try again.'}
E   assert 500 == 200
FAILED <scratch>/voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_the_research_fallback_reads_and_saves_in_the_workspace
============================== 1 failed in 0.96s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_the_research_fallback_reads_and_saves_in_the_workspace
============================== 1 passed in 0.91s ===============================
```

```
============================== 1 passed in 1.12s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

## Reasons

- **Tests the item.** The research fallback reads and saves in the workspace.
- **Real path.** The real routes (projects_handler's resolver), the real generator (`projects.generate_personas` through its job) and the real research steps, over the moto world of the workspace suites (two workspaces and the deployment, each with its own rows); only Bedrock, the image model and the state machine are the suites' stand-ins.
- **Not a tautology.** The expected keys, rows and answers are the test's literals over its own two workspaces and deployment, not values computed.
- **Fails on the break.** With the break (projects: `projects_table, project_id, 'research', build, now=now_dt, workspace=workspace,` hands on no workspace (`workspace=None`, the code before at that point)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.237.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
