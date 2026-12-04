---
item: 7.237.00
test: voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_a_workspaces_generation_never_reads_the_boards_even_when_asked
digest: 27ab728ff7d02a7537eaa45387b26f82043c921ac90dad608eebea85bb16cdb7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: bd21202f1
tree: 3ae5d0e2a8d959c2621b13a0e28d46780a93aae7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_a_workspaces_generation_never_reads_the_boards_even_when_asked
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

projects: `feature_requests = config_context(filters, workspace=workspace)` hands on no workspace (`workspace=None`, the code before at that point).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -2850,7 +2850,7 @@
         )
         # Board requests (opt-in, a separate source): the analysis and every persona call read them (never in a
         # workspace: the boards' one table is the deployment's).
-        feature_requests = config_context(filters, workspace=workspace)
+        feature_requests = config_context(filters, workspace=None)
         chain_steps = with_feature_requests(
             chain_steps, feature_requests, (PERSONA_KNOWLEDGE_STEP, PERSONA_SYNTHESIS_STEP),
         )
```

## Red

```
_____ test_a_workspaces_generation_never_reads_the_boards_even_when_asked ______
<scratch>/voc-datalake/lambda/api/projects.py:2853: in generate_personas
    feature_requests = config_context(filters, workspace=None)
                       ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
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

The above exception was the direct cause of the following exception:
<scratch>/voc-datalake/lambda/shared/jobs.py:479: in wrapper
    result = func(ctx, project_id, job_id, config)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/jobs/persona_generator/handler.py:38: in handle_job
    return generate_personas(project_id, filters, progress_callback=progress_callback,
<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py:712: in decorate
    response = method(*args, **kwargs)
               ^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/api/projects.py:2910: in generate_personas
    raise _persona_generation_failure(e, corpus, time.time() - overall_start) from e
E   shared.exceptions.ServiceError: Failed to generate personas. Please try again.

The above exception was the direct cause of the following exception:
<scratch>/voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py:239: in test_a_workspaces_generation_never_reads_the_boards_even_when_asked
    result = _generate(WS, include_feature_requests=True)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py:123: in _generate
    return H.handle_job(event)
           ^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/jobs.py:502: in wrapper
    raise ServiceError(error_message) from e
E   shared.exceptions.ServiceError: Persona generation failed
FAILED <scratch>/voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_a_workspaces_generation_never_reads_the_boards_even_when_asked
============================== 1 failed in 0.77s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/persona_generator/test/test_persona_generation_workspace.py::test_a_workspaces_generation_never_reads_the_boards_even_when_asked
============================== 1 passed in 0.71s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

```
============================== 1 passed in 0.71s ===============================
```

## Reasons

- **Tests the item.** A workspaces generation never reads the boards even when asked.
- **Real path.** The real routes (projects_handler's resolver), the real generator (`projects.generate_personas` through its job) and the real research steps, over the moto world of the workspace suites (two workspaces and the deployment, each with its own rows); only Bedrock, the image model and the state machine are the suites' stand-ins.
- **Not a tautology.** The expected keys, rows and answers are the test's literals over its own two workspaces and deployment, not values computed.
- **Fails on the break.** With the break (projects: `feature_requests = config_context(filters, workspace=workspace)` hands on no workspace (`workspace=None`, the code before at that point)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
