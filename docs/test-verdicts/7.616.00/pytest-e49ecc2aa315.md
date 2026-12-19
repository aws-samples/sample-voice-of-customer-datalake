---
item: 7.616.00
test: voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_the_parameter_wins_over_a_stale_token[parameter-inherit-token-aws_review]
digest: 507abf4268bc4e186bd918a348b40181ade52e8c63817c0225b2f39d4a704cc3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_the_parameter_wins_over_a_stale_token[parameter-inherit-token-aws_review]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

A stale deploy-time token in the env wins over the record read from its parameter. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/agents_engineering_judgement_routes.py
+++ b/voc-datalake/lambda/shared/agents_engineering_judgement_routes.py
@@ -44,1 +44,1 @@
-    env = request_env()
+    env = {**request_env(), **{k: v for k, v in __import__('os').environ.items() if k == 'ENGINEERING_FABLE_RETENTION'}}
```

## Red

```
_ test_the_parameter_wins_over_a_stale_token[parameter-inherit-token-aws_review] _
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py:124: in test_the_parameter_wins_over_a_stale_token
    assert _lines(lambda_context) == dict.fromkeys(sorted(SEATS), shown)
E   AssertionError: assert {'commit-revi..., False), ...} == {'commit-revi...e, True), ...}
E     
E     Differing items:
E     {'pr-reviewer': (True, 'fable', False)} != {'pr-reviewer': (False, None, True)}
E     {'commit-reviewer': (True, 'fable', False)} != {'commit-reviewer': (False, None, True)}
E     {'final-go': (True, 'fable', False)} != {'final-go': (False, None, True)}
E     {'hunter': (True, 'fable', False)} != {'hunter': (False, None, True)}
E     {'plan-reviewer': (True, 'fable', False)} != {'plan-reviewer': (False, None, True)}
E     {'coordinator': (True, 'fable', False)} != {'coordinator': (False, None, True)}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_the_parameter_wins_over_a_stale_token[parameter-inherit-token-aws_review]
============================== 1 failed in 2.08s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_the_parameter_wins_over_a_stale_token[parameter-inherit-token-aws_review]
============================== 1 passed in 2.00s ===============================
```

```
============================== 1 passed in 1.97s ===============================
```

```
============================== 1 passed in 1.96s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; the seats read the record at request time)'s rules, the one the break above breaks (a stale deploy-time token in the env wins over the record read from its parameter).
- **real_path**: it drives the product's own code (agents_engineering_judgement_routes.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
