---
item: 7.237.00
test: voc-datalake/lambda/research/test/test_research_workspace.py::test_a_workspaces_research_never_reads_the_boards_even_when_asked
digest: 1fb681b882fab8ddc56b7d4f7230d5e7941dcdd3717a984283ed1427a2f10e58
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
______ test_a_workspaces_research_never_reads_the_boards_even_when_asked _______
<scratch>/voc-datalake/lambda/research/test/test_research_workspace.py:153: in test_a_workspaces_research_never_reads_the_boards_even_when_asked
    result = _state('initialize', WS, lambda_context, research_config=dict(WITH_REQUESTS))
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/research/test/test_research_workspace.py:98: in _state
    return rsh.lambda_handler(event, lambda_context)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/e2e_tag.py:85: in wrapper
    return func(event, context)
           ^^^^^^^^^^^^^^^^^^^^
    return lambda_handler(event, context, *args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    response = lambda_handler(event, context, **kwargs)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    response = lambda_handler(event, context, *args, **kwargs)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/invocation_cost.py:89: in wrapper
    return func(event, context)
           ^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/model_profile.py:142: in wrapper
    return func(event, context)
           ^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/research/research_step_handler.py:929: in lambda_handler
    return handler(event, workspace=event_scope(event))
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    response = method(*args, **kwargs)
               ^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/research/research_step_handler.py:551: in step_initialize
    feature_requests = config_context(config, workspace=None)
                       ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/feature_request_context.py:216: in config_context
    return feature_request_context(asked=wants_feature_requests(config), board_ids=config.get(BOARD_IDS_FIELD),
<scratch>/voc-datalake/lambda/shared/feature_request_context.py:199: in feature_request_context
    evidence = load_feature_request_evidence(board_ids=received_board_ids(board_ids), days=_window(days),
<home>/<python>/lib/python3.15/unittest/mock.py:1176: in __call__
    return self._mock_call(*args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<home>/<python>/lib/python3.15/unittest/mock.py:1180: in _mock_call
    return self._execute_mock_call(*args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<home>/<python>/lib/python3.15/unittest/mock.py:1241: in _execute_mock_call
    raise effect
E   AssertionError: board requests read
FAILED <scratch>/voc-datalake/lambda/research/test/test_research_workspace.py::test_a_workspaces_research_never_reads_the_boards_even_when_asked
============================== 1 failed in 0.44s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/research/test/test_research_workspace.py::test_a_workspaces_research_never_reads_the_boards_even_when_asked
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.36s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

## Reasons

- **Tests the item.** A workspaces research never reads the boards even when asked.
- **Real path.** The real routes (projects_handler's resolver), the real generator (`projects.generate_personas` through its job) and the real research steps, over the moto world of the workspace suites (two workspaces and the deployment, each with its own rows); only Bedrock, the image model and the state machine are the suites' stand-ins.
- **Not a tautology.** The expected keys, rows and answers are the test's literals over its own two workspaces and deployment, not values computed.
- **Fails on the break.** With the break (research_step_handler: `feature_requests = config_context(config, workspace=workspace)` hands on no workspace (`workspace=None`, the code before at that point)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.237.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
