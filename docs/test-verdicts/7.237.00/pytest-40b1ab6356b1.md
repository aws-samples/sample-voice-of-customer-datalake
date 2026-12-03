---
item: 7.237.00
test: voc-datalake/lambda/research/test/test_research_workspace.py::test_a_workspaces_research_never_reads_the_boards_even_when_asked
digest: 2dd2b4d2836b667d5097f3201a394d110543ab5476890b4265d0d1c1a204c103
verdict: ACCEPT
evaluator: voc-eval/145
author: voc-mp-e/author
sha: cf863f02f
tree: 9f0816e9a3b3ec1f07bdce707763b8e956897b28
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/research/test/test_research_workspace.py::test_a_workspaces_research_never_reads_the_boards_even_when_asked
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

research_step_handler: `feature_requests = config_context(config, workspace=workspace)` hands on no workspace (`workspace=None`, the code before at that point).

```diff
diff --git a/voc-datalake/lambda/research/research_step_handler.py b/voc-datalake/lambda/research/research_step_handler.py
--- a/voc-datalake/lambda/research/research_step_handler.py
+++ b/voc-datalake/lambda/research/research_step_handler.py
@@ -548,7 +548,7 @@
     # Board requests (opt-in, a separate source): their own fenced section after the reviews, cited
     # [FR:<id>]. They ride the feedback block's claim-check, so the state machine carries only ids. Never in a
     # workspace: the boards' one table is the deployment's (``config_context``).
-    feature_requests = config_context(config, workspace=workspace)
+    feature_requests = config_context(config, workspace=None)
 
     # The block is far larger than a Step Functions state may be; only step_analyze needs it.
     _stash_feedback_context(job_id, feedback_context + feature_requests.section)
```

## Red

```
collected 1 item
voc-datalake/lambda/research/test/test_research_workspace.py F           [100%]
voc-datalake/lambda/research/test/test_research_workspace.py:153: in test_a_workspaces_research_never_reads_the_boards_even_when_asked
voc-datalake/lambda/research/test/test_research_workspace.py:98: in _state
voc-datalake/lambda/shared/e2e_tag.py:85: in wrapper
voc-datalake/lambda/shared/invocation_cost.py:89: in wrapper
voc-datalake/lambda/shared/model_profile.py:139: in wrapper
voc-datalake/lambda/research/research_step_handler.py:929: in lambda_handler
E   AssertionError: board requests read
FAILED voc-datalake/lambda/research/test/test_research_workspace.py::test_a_workspaces_research_never_reads_the_boards_even_when_asked
```

## Green

After `research_step_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/research/test/test_research_workspace.py .           [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/research/test/test_research_workspace.py .           [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/research/test/test_research_workspace.py .           [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspaces research never reads the boards even when asked.
- **Real path.** The real routes (projects_handler's resolver), the real generator (`projects.generate_personas` through its job) and the real research steps, over the moto world of the workspace suites (two workspaces and the deployment, each with its own rows); only Bedrock, the image model and the state machine are the suites' stand-ins.
- **Not a tautology.** The expected keys, rows and answers are the test's literals over its own two workspaces and deployment, not values computed.
- **Fails on the break.** With the break (research_step_handler: `feature_requests = config_context(config, workspace=workspace)` hands on no workspace (`workspace=None`, the code before at that point)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f), the first record of this test: the Break, Red and Green above are this run's.
- **Judged** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f), the first record of this test: the Break, Red and Green above are this run's.
