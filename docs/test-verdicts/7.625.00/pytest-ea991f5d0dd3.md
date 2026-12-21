---
item: 7.625.00
test: voc-datalake/lambda/api/test/test_agents_engineering_models_check.py::test_a_model_the_check_fails_is_listed_greyed_with_the_checks_words
digest: 742e8dcf3a7ebf253f12e037631187e86f2b3007c423cb7003ca67b15516349e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 956c28fc7da744168f48f4d877bf66b90526081d
tree: 8e1f81c183e76440024dc8e7201293b674185a81
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The agents read the model check too: a plan step and an engineering run start only on a model the deployment can call, falling within its family to one that passes, and are refused in the check's wor…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_models_check.py::test_a_model_the_check_fails_is_listed_greyed_with_the_checks_words
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with 7.625.00's first parts applied, unstaged: S3's hand-over 2 and voc-mp-d's -7621-2 and -7625-4) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

The Registry no longer lists a model the check fails among the greyed refused ones, so its check words are missing. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/model_choices.py
+++ b/voc-datalake/lambda/engineering/model_choices.py
@@ -132,1 +132,1 @@
-        failing = {model: check_refusal(model) for model in native_models(env) & failing_now() if model not in held}
+        failing: dict[str, str] = {}
```

## Red

```
_____ test_a_model_the_check_fails_is_listed_greyed_with_the_checks_words ______
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_models_check.py:37: in test_a_model_the_check_fails_is_listed_greyed_with_the_checks_words
    assert (OPUS in body['bedrock_enabled'], SONNET in body['bedrock_enabled'], body['bedrock_refused'].get(OPUS)) == (
E   AssertionError: assert (False, True, None) == (False, True,...hat can run)')
E     
E     At index 2 diff: None != 'global.anthropic.claude-opus-5-5 does not pass the model check now (it cannot be called in this account): check Administration -> AI models (GET /settings/model lists what can run)'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_models_check.py::test_a_model_the_check_fails_is_listed_greyed_with_the_checks_words
============================== 1 failed in 2.31s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_models_check.py::test_a_model_the_check_fails_is_listed_greyed_with_the_checks_words
============================== 1 passed in 2.23s ===============================
```

```
============================== 1 passed in 2.16s ===============================
```

```
============================== 1 passed in 2.18s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S3: the engineering runs and the plan step read the model check)'s rules, the one the break above breaks (the Registry no longer lists a model the check fails among the greyed refused ones, so its check words are missing).
- **real_path**: it drives the product's own code (model_choices.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
