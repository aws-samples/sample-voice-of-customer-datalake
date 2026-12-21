---
item: 7.623.00
test: voc-datalake/lambda/processor/test/test_handler_concurrency.py::TestPartialBatchSemanticsUnderConcurrency::test_a_refused_batch_is_judged_by_bedrock_and_stores_every_record
digest: d8921cea310886bed0e756d530a11fc99f6fe306ef36af19f2b735e96aac3e8a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 70aceb5cd9e9613eff1765b11ce6f6ffed48688f
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The pickers' API, the model resolution and every model call read 7.618.00's model check: the lists hold only the models the deployment can call, and the data path is never refused by the check, only…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_handler_concurrency.py::TestPartialBatchSemanticsUnderConcurrency::test_a_refused_batch_is_judged_by_bedrock_and_stores_every_record
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

The processor's model calls can be refused by the model check instead of always walking to Bedrock. In the scratch tree:

```diff
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -558,1 +558,1 @@
-        converse_fn=functools.partial(converse_detailed, never_refused=True), raise_on_throttle=raise_on_throttle,
+        converse_fn=functools.partial(converse_detailed, never_refused=False), raise_on_throttle=raise_on_throttle,
```

## Red

```
_ TestPartialBatchSemanticsUnderConcurrency.test_a_refused_batch_is_judged_by_bedrock_and_stores_every_record _
<scratch>/voc-datalake/lambda/processor/test/test_handler_concurrency.py:237: in test_a_refused_batch_is_judged_by_bedrock_and_stores_every_record
    response = handler.lambda_handler(_event(bodies), _context())
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/logging/logger.py:554: in decorate
    return lambda_handler(event, context, *args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py:351: in decorate
    response = lambda_handler(event, context, **kwargs)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/metrics/provider/base.py:208: in decorate
    response = lambda_handler(event, context, *args, **kwargs)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/invocation_cost.py:89: in wrapper
    return func(event, context)
           ^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/batch.py:101: in lambda_handler
    return process_partial_response(event, record_handler, processor, context)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/utilities/batch/decorators.py:259: in process_partial_response
    with processor(records, record_handler, context):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/utilities/batch/base.py:166: in __exit__
    self._clean()
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/utilities/batch/base.py:329: in _clean
    raise BatchProcessingError(
E   aws_lambda_powertools.utilities.batch.exceptions.BatchProcessingError: All records failed processing. 10 individual errors logged separately below.
E   
E   Traceback (most recent call last):
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/utilities/batch/base.py", line 564, in _process_record
E       result = self.handler(record=data)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1285, in record_handler
E       return _handled(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1302, in _handled
E       return _process_record(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1376, in _process_record
E       return _processed(raw_record, idempotency_key, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1473, in _processed
E       return _process_and_write(raw_record, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1590, in _process_and_write
E       return _write_processed(raw_record, process_feedback(raw_record, scope), scope)
E                                           ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 886, in process_feedback
E       return build_feedback_item(raw_record, feedback_id, now, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 911, in build_feedback_item
E       enrichment = run_enrichment(
E           raw_record,
E       ...<2 lines>...
E           categories_config,
E       )
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 587, in run_enrichment
E       llm_result = steps.llm(raw_record)
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 555, in invoke_bedrock_llm
E       return invoke_enrichment_llm(
E           raw_record, build_categories_instruction(scope),
E       ...<2 lines>...
E           dimensions_config=get_dimensions_config(scope),
E       )
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 412, in invoke_enrichment_llm
E       answer = ask()
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 397, in ask
E       return (converse_fn or converse)(
E              ~~~~~~~~~~~~~~~~~~~~~~~~~^
E           prompt=user_prompt,
E           ^^^^^^^^^^^^^^^^^^^
E       ...<9 lines>...
E           step_name='feedback_enrichment',
E           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       )
E       ^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/test/test_handler_concurrency.py", line 228, in bedrock_judges
E       raise NoModelAvailable
E   shared.model_pick.NoModelAvailable: No model is available for this right now: check Administration -> AI models (GET /settings/model lists what can run).
E   
E   Traceback (most recent call last):
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/utilities/batch/base.py", line 564, in _process_record
E       result = self.handler(record=data)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1285, in record_handler
E       return _handled(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1302, in _handled
E       return _process_record(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1376, in _process_record
E       return _processed(raw_record, idempotency_key, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1473, in _processed
E       return _process_and_write(raw_record, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1590, in _process_and_write
E       return _write_processed(raw_record, process_feedback(raw_record, scope), scope)
E                                           ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 886, in process_feedback
E       return build_feedback_item(raw_record, feedback_id, now, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 911, in build_feedback_item
E       enrichment = run_enrichment(
E           raw_record,
E       ...<2 lines>...
E           categories_config,
E       )
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 587, in run_enrichment
E       llm_result = steps.llm(raw_record)
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 555, in invoke_bedrock_llm
E       return invoke_enrichment_llm(
E           raw_record, build_categories_instruction(scope),
E       ...<2 lines>...
E           dimensions_config=get_dimensions_config(scope),
E       )
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 412, in invoke_enrichment_llm
E       answer = ask()
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 397, in ask
E       return (converse_fn or converse)(
E              ~~~~~~~~~~~~~~~~~~~~~~~~~^
E           prompt=user_prompt,
E           ^^^^^^^^^^^^^^^^^^^
E       ...<9 lines>...
E           step_name='feedback_enrichment',
E           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       )
E       ^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/test/test_handler_concurrency.py", line 228, in bedrock_judges
E       raise NoModelAvailable
E   shared.model_pick.NoModelAvailable: No model is available for this right now: check Administration -> AI models (GET /settings/model lists what can run).
E   
E   Traceback (most recent call last):
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/utilities/batch/base.py", line 564, in _process_record
E       result = self.handler(record=data)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1285, in record_handler
E       return _handled(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1302, in _handled
E       return _process_record(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1376, in _process_record
E       return _processed(raw_record, idempotency_key, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1473, in _processed
E       return _process_and_write(raw_record, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1590, in _process_and_write
E       return _write_processed(raw_record, process_feedback(raw_record, scope), scope)
E                                           ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 886, in process_feedback
E       return build_feedback_item(raw_record, feedback_id, now, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 911, in build_feedback_item
E       enrichment = run_enrichment(
E           raw_record,
E       ...<2 lines>...
E           categories_config,
E       )
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 587, in run_enrichment
E       llm_result = steps.llm(raw_record)
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 555, in invoke_bedrock_llm
E       return invoke_enrichment_llm(
E           raw_record, build_categories_instruction(scope),
E       ...<2 lines>...
E           dimensions_config=get_dimensions_config(scope),
E       )
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 412, in invoke_enrichment_llm
E       answer = ask()
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 397, in ask
E       return (converse_fn or converse)(
E              ~~~~~~~~~~~~~~~~~~~~~~~~~^
E           prompt=user_prompt,
E           ^^^^^^^^^^^^^^^^^^^
E       ...<9 lines>...
E           step_name='feedback_enrichment',
E           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       )
E       ^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/test/test_handler_concurrency.py", line 228, in bedrock_judges
E       raise NoModelAvailable
E   shared.model_pick.NoModelAvailable: No model is available for this right now: check Administration -> AI models (GET /settings/model lists what can run).
E   
E   Traceback (most recent call last):
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/utilities/batch/base.py", line 564, in _process_record
E       result = self.handler(record=data)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1285, in record_handler
E       return _handled(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1302, in _handled
E       return _process_record(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1376, in _process_record
E       return _processed(raw_record, idempotency_key, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1473, in _processed
E       return _process_and_write(raw_record, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1590, in _process_and_write
E       return _write_processed(raw_record, process_feedback(raw_record, scope), scope)
E                                           ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 886, in process_feedback
E       return build_feedback_item(raw_record, feedback_id, now, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 911, in build_feedback_item
E       enrichment = run_enrichment(
E           raw_record,
E       ...<2 lines>...
E           categories_config,
E       )
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 587, in run_enrichment
E       llm_result = steps.llm(raw_record)
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 555, in invoke_bedrock_llm
E       return invoke_enrichment_llm(
E           raw_record, build_categories_instruction(scope),
E       ...<2 lines>...
E           dimensions_config=get_dimensions_config(scope),
E       )
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 412, in invoke_enrichment_llm
E       answer = ask()
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 397, in ask
E       return (converse_fn or converse)(
E              ~~~~~~~~~~~~~~~~~~~~~~~~~^
E           prompt=user_prompt,
E           ^^^^^^^^^^^^^^^^^^^
E       ...<9 lines>...
E           step_name='feedback_enrichment',
E           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       )
E       ^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/test/test_handler_concurrency.py", line 228, in bedrock_judges
E       raise NoModelAvailable
E   shared.model_pick.NoModelAvailable: No model is available for this right now: check Administration -> AI models (GET /settings/model lists what can run).
E   
E   Traceback (most recent call last):
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/utilities/batch/base.py", line 564, in _process_record
E       result = self.handler(record=data)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1285, in record_handler
E       return _handled(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1302, in _handled
E       return _process_record(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1376, in _process_record
E       return _processed(raw_record, idempotency_key, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1473, in _processed
E       return _process_and_write(raw_record, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1590, in _process_and_write
E       return _write_processed(raw_record, process_feedback(raw_record, scope), scope)
E                                           ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 886, in process_feedback
E       return build_feedback_item(raw_record, feedback_id, now, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 911, in build_feedback_item
E       enrichment = run_enrichment(
E           raw_record,
E       ...<2 lines>...
E           categories_config,
E       )
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 587, in run_enrichment
E       llm_result = steps.llm(raw_record)
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 555, in invoke_bedrock_llm
E       return invoke_enrichment_llm(
E           raw_record, build_categories_instruction(scope),
E       ...<2 lines>...
E           dimensions_config=get_dimensions_config(scope),
E       )
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 412, in invoke_enrichment_llm
E       answer = ask()
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 397, in ask
E       return (converse_fn or converse)(
E              ~~~~~~~~~~~~~~~~~~~~~~~~~^
E           prompt=user_prompt,
E           ^^^^^^^^^^^^^^^^^^^
E       ...<9 lines>...
E           step_name='feedback_enrichment',
E           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       )
E       ^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/test/test_handler_concurrency.py", line 228, in bedrock_judges
E       raise NoModelAvailable
E   shared.model_pick.NoModelAvailable: No model is available for this right now: check Administration -> AI models (GET /settings/model lists what can run).
E   
E   Traceback (most recent call last):
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/utilities/batch/base.py", line 564, in _process_record
E       result = self.handler(record=data)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1285, in record_handler
E       return _handled(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1302, in _handled
E       return _process_record(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1376, in _process_record
E       return _processed(raw_record, idempotency_key, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1473, in _processed
E       return _process_and_write(raw_record, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1590, in _process_and_write
E       return _write_processed(raw_record, process_feedback(raw_record, scope), scope)
E                                           ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 886, in process_feedback
E       return build_feedback_item(raw_record, feedback_id, now, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 911, in build_feedback_item
E       enrichment = run_enrichment(
E           raw_record,
E       ...<2 lines>...
E           categories_config,
E       )
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 587, in run_enrichment
E       llm_result = steps.llm(raw_record)
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 555, in invoke_bedrock_llm
E       return invoke_enrichment_llm(
E           raw_record, build_categories_instruction(scope),
E       ...<2 lines>...
E           dimensions_config=get_dimensions_config(scope),
E       )
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 412, in invoke_enrichment_llm
E       answer = ask()
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 397, in ask
E       return (converse_fn or converse)(
E              ~~~~~~~~~~~~~~~~~~~~~~~~~^
E           prompt=user_prompt,
E           ^^^^^^^^^^^^^^^^^^^
E       ...<9 lines>...
E           step_name='feedback_enrichment',
E           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       )
E       ^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/test/test_handler_concurrency.py", line 228, in bedrock_judges
E       raise NoModelAvailable
E   shared.model_pick.NoModelAvailable: No model is available for this right now: check Administration -> AI models (GET /settings/model lists what can run).
E   
E   Traceback (most recent call last):
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/utilities/batch/base.py", line 564, in _process_record
E       result = self.handler(record=data)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1285, in record_handler
E       return _handled(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1302, in _handled
E       return _process_record(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1376, in _process_record
E       return _processed(raw_record, idempotency_key, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1473, in _processed
E       return _process_and_write(raw_record, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1590, in _process_and_write
E       return _write_processed(raw_record, process_feedback(raw_record, scope), scope)
E                                           ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 886, in process_feedback
E       return build_feedback_item(raw_record, feedback_id, now, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 911, in build_feedback_item
E       enrichment = run_enrichment(
E           raw_record,
E       ...<2 lines>...
E           categories_config,
E       )
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 587, in run_enrichment
E       llm_result = steps.llm(raw_record)
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 555, in invoke_bedrock_llm
E       return invoke_enrichment_llm(
E           raw_record, build_categories_instruction(scope),
E       ...<2 lines>...
E           dimensions_config=get_dimensions_config(scope),
E       )
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 412, in invoke_enrichment_llm
E       answer = ask()
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 397, in ask
E       return (converse_fn or converse)(
E              ~~~~~~~~~~~~~~~~~~~~~~~~~^
E           prompt=user_prompt,
E           ^^^^^^^^^^^^^^^^^^^
E       ...<9 lines>...
E           step_name='feedback_enrichment',
E           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       )
E       ^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/test/test_handler_concurrency.py", line 228, in bedrock_judges
E       raise NoModelAvailable
E   shared.model_pick.NoModelAvailable: No model is available for this right now: check Administration -> AI models (GET /settings/model lists what can run).
E   
E   Traceback (most recent call last):
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/utilities/batch/base.py", line 564, in _process_record
E       result = self.handler(record=data)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1285, in record_handler
E       return _handled(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1302, in _handled
E       return _process_record(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1376, in _process_record
E       return _processed(raw_record, idempotency_key, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1473, in _processed
E       return _process_and_write(raw_record, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1590, in _process_and_write
E       return _write_processed(raw_record, process_feedback(raw_record, scope), scope)
E                                           ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 886, in process_feedback
E       return build_feedback_item(raw_record, feedback_id, now, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 911, in build_feedback_item
E       enrichment = run_enrichment(
E           raw_record,
E       ...<2 lines>...
E           categories_config,
E       )
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 587, in run_enrichment
E       llm_result = steps.llm(raw_record)
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 555, in invoke_bedrock_llm
E       return invoke_enrichment_llm(
E           raw_record, build_categories_instruction(scope),
E       ...<2 lines>...
E           dimensions_config=get_dimensions_config(scope),
E       )
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 412, in invoke_enrichment_llm
E       answer = ask()
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 397, in ask
E       return (converse_fn or converse)(
E              ~~~~~~~~~~~~~~~~~~~~~~~~~^
E           prompt=user_prompt,
E           ^^^^^^^^^^^^^^^^^^^
E       ...<9 lines>...
E           step_name='feedback_enrichment',
E           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       )
E       ^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/test/test_handler_concurrency.py", line 228, in bedrock_judges
E       raise NoModelAvailable
E   shared.model_pick.NoModelAvailable: No model is available for this right now: check Administration -> AI models (GET /settings/model lists what can run).
E   
E   Traceback (most recent call last):
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/utilities/batch/base.py", line 564, in _process_record
E       result = self.handler(record=data)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1285, in record_handler
E       return _handled(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1302, in _handled
E       return _process_record(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1376, in _process_record
E       return _processed(raw_record, idempotency_key, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1473, in _processed
E       return _process_and_write(raw_record, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1590, in _process_and_write
E       return _write_processed(raw_record, process_feedback(raw_record, scope), scope)
E                                           ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 886, in process_feedback
E       return build_feedback_item(raw_record, feedback_id, now, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 911, in build_feedback_item
E       enrichment = run_enrichment(
E           raw_record,
E       ...<2 lines>...
E           categories_config,
E       )
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 587, in run_enrichment
E       llm_result = steps.llm(raw_record)
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 555, in invoke_bedrock_llm
E       return invoke_enrichment_llm(
E           raw_record, build_categories_instruction(scope),
E       ...<2 lines>...
E           dimensions_config=get_dimensions_config(scope),
E       )
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 412, in invoke_enrichment_llm
E       answer = ask()
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 397, in ask
E       return (converse_fn or converse)(
E              ~~~~~~~~~~~~~~~~~~~~~~~~~^
E           prompt=user_prompt,
E           ^^^^^^^^^^^^^^^^^^^
E       ...<9 lines>...
E           step_name='feedback_enrichment',
E           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       )
E       ^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/test/test_handler_concurrency.py", line 228, in bedrock_judges
E       raise NoModelAvailable
E   shared.model_pick.NoModelAvailable: No model is available for this right now: check Administration -> AI models (GET /settings/model lists what can run).
E   
E   Traceback (most recent call last):
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/utilities/batch/base.py", line 564, in _process_record
E       result = self.handler(record=data)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1285, in record_handler
E       return _handled(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1302, in _handled
E       return _process_record(raw_record)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1376, in _process_record
E       return _processed(raw_record, idempotency_key, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1473, in _processed
E       return _process_and_write(raw_record, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 1590, in _process_and_write
E       return _write_processed(raw_record, process_feedback(raw_record, scope), scope)
E                                           ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 886, in process_feedback
E       return build_feedback_item(raw_record, feedback_id, now, scope)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 911, in build_feedback_item
E       enrichment = run_enrichment(
E           raw_record,
E       ...<2 lines>...
E           categories_config,
E       )
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 587, in run_enrichment
E       llm_result = steps.llm(raw_record)
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/handler.py", line 555, in invoke_bedrock_llm
E       return invoke_enrichment_llm(
E           raw_record, build_categories_instruction(scope),
E       ...<2 lines>...
E           dimensions_config=get_dimensions_config(scope),
E       )
E     File "<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
E       response = method(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 412, in invoke_enrichment_llm
E       answer = ask()
E     File "<scratch>/voc-datalake/lambda/shared/categorization.py", line 397, in ask
E       return (converse_fn or converse)(
E              ~~~~~~~~~~~~~~~~~~~~~~~~~^
E           prompt=user_prompt,
E           ^^^^^^^^^^^^^^^^^^^
E       ...<9 lines>...
E           step_name='feedback_enrichment',
E           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       )
E       ^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1176, in __call__
E       return self._mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
E       return self._execute_mock_call(*args, **kwargs)
E              ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
E     File "<python>/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
E       result = effect(*args, **kwargs)
E     File "<scratch>/voc-datalake/lambda/processor/test/test_handler_concurrency.py", line 228, in bedrock_judges
E       raise NoModelAvailable
E   shared.model_pick.NoModelAvailable: No model is available for this right now: check Administration -> AI models (GET /settings/model lists what can run).
FAILED <scratch>/voc-datalake/lambda/processor/test/test_handler_concurrency.py::TestPartialBatchSemanticsUnderConcurrency::test_a_refused_batch_is_judged_by_bedrock_and_stores_every_record
============================== 1 failed in 2.10s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_handler_concurrency.py::TestPartialBatchSemanticsUnderConcurrency::test_a_refused_batch_is_judged_by_bedrock_and_stores_every_record
============================== 1 passed in 2.01s ===============================
```

```
============================== 1 passed in 2.00s ===============================
```

```
============================== 1 passed in 2.01s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (the processor's model calls can be refused by the model check instead of always walking to Bedrock).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
