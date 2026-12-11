---
item: 7.237.00
test: voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_a_workspace_start_asking_for_board_requests_is_refused_and_nothing_starts[generate]
digest: a47574ed940931f7b69fa5d89504d125e6062bac8ddd8f18b335cd3fc1912b9e
verdict: ACCEPT
evaluator: voc-eval/248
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_a_workspace_start_asking_for_board_requests_is_refused_and_nothing_starts[generate]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

A workspace's start asking for board requests is not refused.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1237,7 +1237,7 @@
     """A persona generation's or research's 400 before any job when, in a workspace, its body asks for the feedback
     boards' requests: their one table (voc-feature-requests) is the deployment's, with no workspace path yet (the
     workers skip them there too, shared/feature_request_context.py ``config_context``)."""
-    if workspace is not None and feature_request_context.wants_feature_requests(config):
+    if False:
         raise ValidationError(feature_request_context.EVIDENCE_NOT_IN_WORKSPACE_MESSAGE)
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py F [100%]
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py:186: in test_a_workspace_start_asking_for_board_requests_is_refused_and_nothing_starts
<python>/lib/python3.15/contextlib.py:210: in __exit__
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py:107: in _nothing_starts
<python>/lib/python3.15/contextlib.py:210: in __exit__
voc-datalake/lambda/api/test/workspace_route_cases.py:46: in nothing_changes
E   AssertionError
FAILED voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_a_workspace_start_asking_for_board_requests_is_refused_and_nothing_starts[generate]
========================= 1 failed, 1 warning in 0.98s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.94s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.94s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.95s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspace start asking for board requests is refused and nothing starts.
- **Real path.** The real routes (projects_handler's resolver), the real generator (`projects.generate_personas` through its job) and the real research steps, over the moto world of the workspace suites (two workspaces and the deployment, each with its own rows); only Bedrock, the image model and the state machine are the suites' stand-ins.
- **Not a tautology.** The expected keys, rows and answers are the test's literals over its own two workspaces and deployment, not values computed.
- **Fails on the break.** With the break (a workspace's start asking for board requests is not refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.237.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
