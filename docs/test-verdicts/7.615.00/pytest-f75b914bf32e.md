---
item: 7.615.00
test: voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py::test_the_start_function_refuses_a_listing_with_no_key_parameter
digest: 6da46a0ec6ba0d7fa51b9deebce64091c8895929f67f9cc36fd7715a026922cb
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py::test_the_start_function_refuses_a_listing_with_no_key_parameter
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

A listing is handed on with no key parameter. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/handler.py
+++ b/voc-datalake/lambda/engineering/runtime/handler.py
@@ -2296,1 +2296,1 @@
-    if not KEY_PARAMETER_RE.fullmatch(os.environ.get(harness_switch.KEY_PARAMETER_ENV, '')):
+    if False:
```

## Red

```
_______ test_the_start_function_refuses_a_listing_with_no_key_parameter ________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py:383: in test_the_start_function_refuses_a_listing_with_no_key_parameter
    handler.start_handler({'action': 'list_kiro_models', 'listing': {'id': LISTING, 'started_at': T0}}, None)
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/metrics/provider/base.py:208: in decorate
    response = lambda_handler(event, context, *args, **kwargs)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/invocation_cost.py:89: in wrapper
    return func(event, context)
           ^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/engineering/runtime/handler.py:2247: in start_handler
    beside = _beside_a_start(event)
             ^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/engineering/runtime/handler.py:2224: in _beside_a_start
    return list_kiro_models(event)
           ^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/engineering/runtime/handler.py:2298: in list_kiro_models
    _hand_on_runtime(state.to_event())
<scratch>/voc-datalake/lambda/engineering/runtime/handler.py:551: in _hand_on_runtime
    invoke_lambda_async(os.environ['ENGINEERING_RUNTIME_FUNCTION'], event)
                        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<frozen os>:729: in __getitem__
    ???
E   KeyError: 'ENGINEERING_RUNTIME_FUNCTION'
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py::test_the_start_function_refuses_a_listing_with_no_key_parameter
============================== 1 failed in 0.61s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py::test_the_start_function_refuses_a_listing_with_no_key_parameter
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (a listing is handed on with no key parameter).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its `pytest.raises` gets no RuntimeRefused.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
