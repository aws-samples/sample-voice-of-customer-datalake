---
item: 7.618.00
test: voc-datalake/lambda/shared/test/test_model_check.py::test_the_worker_skips_an_event_of_another_release_or_with_no_claim_its_claim_left_to_its_cap[another-release]
digest: 81cc61d44d30e04b90f1ba1814217e69a535ad3fe1df78cdfcb7ddf23e9b15a7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 0e0dec2a1a08758359667afb74b4ccca69b7b499
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_model_check.py::test_the_worker_skips_an_event_of_another_release_or_with_no_claim_its_claim_left_to_its_cap[another-release]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (0e0dec2a1 with every 7.618.00 hand-over voc-lead had taken by 04:34 applied, unstaged: voc-mp-d's eight, voc-mp-g's resume-mark pin, frame wait, cursor v3, engineering reads fix and overflow fix, and voc-mp-e's S1) at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (tree 15c13dce), the gate's own pinned command. The author's tree was not edited.

## Break

The worker runs an event of another release. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_check.py
+++ b/voc-datalake/lambda/shared/model_check.py
@@ -488,1 +488,1 @@
-    if claimed_at is None or event.get('release') != release_now():
+    if claimed_at is None:
```

## Red

```
_ test_the_worker_skips_an_event_of_another_release_or_with_no_claim_its_claim_left_to_its_cap[another-release] _
<scratch>/voc-datalake/lambda/shared/test/test_model_check.py:596: in test_the_worker_skips_an_event_of_another_release_or_with_no_claim_its_claim_left_to_its_cap
    run.assert_not_called()
E   AssertionError: Expected 'mock' to not have been called. Called 1 times.
E   Calls: [call(dynamodb.Table(name='aggregates'), now=1800000000, release='7.618.0', by='unknown', trigger='unknown', models=[('global.anthropic.claude-opus-5-5', 'claude'), ('global.anthropic.claude-sonnet-5-5', 'claude'), ('global.anthropic.claude-sonnet-5', 'claude'), ('global.anthropic.claude-sonnet-4-6', 'claude'), ('global.anthropic.claude-opus-5', 'claude'), ('global.anthropic.claude-opus-4-8', 'claude'), ('global.anthropic.claude-haiku-5-5', 'claude'), ('global.anthropic.claude-haiku-4-5-20251001-v1:0', 'claude'), ('global.anthropic.claude-fable-5-2', 'agent')], access=<function account_access at 0xe83dacd05850>, quota=<function lookup_quota at 0xe83dacd435e0>, probe=<function probe_web_search_model at 0xe83dacd2eb90>, claimed_at=1800000000, quotas_read=True)].
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_the_worker_skips_an_event_of_another_release_or_with_no_claim_its_claim_left_to_its_cap[another-release]
============================== 1 failed in 1.57s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_the_worker_skips_an_event_of_another_release_or_with_no_claim_its_claim_left_to_its_cap[another-release]
============================== 1 passed in 1.54s ===============================
```

```
============================== 1 passed in 1.62s ===============================
```

```
============================== 1 passed in 1.58s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.618.00 (which models the deployment can call: the stored check, S1)'s rules, the one the break above breaks (the worker runs an event of another release).
- **real_path**: it drives the product's own code (model_check.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
