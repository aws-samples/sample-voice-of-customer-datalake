---
item: 7.618.00
test: voc-datalake/lambda/shared/test/test_model_check.py::test_each_stored_check_logs_every_verdict
digest: 2daaa7d191806ef34cfd201da9d002b1d6455d4857c36eb12954266199aab66a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: b737a8ada2cba6f5487fe5806c9c6a3db1b48354
tree: febaa49ff8b5a842676987f24417834e5cd11cc2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_check.py::test_each_stored_check_logs_every_verdict
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (0e0dec2a1 with every 7.618.00 hand-over voc-lead had taken by 04:34 applied, unstaged: voc-mp-d's eight, voc-mp-g's resume-mark pin, frame wait, cursor v3, engineering reads fix and overflow fix, and voc-mp-e's S1) at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (tree 15c13dce), the gate's own pinned command. The author's tree was not edited.

## Break

Each check's log no longer holds each model's read. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_check.py
+++ b/voc-datalake/lambda/shared/model_check.py
@@ -304,1 +304,1 @@
-        'models': {model_id: {'status': e.status, 'read': e.read} for model_id, e in entries.items()}})
+        'models': {model_id: {'status': e.status} for model_id, e in entries.items()}})
```

## Red

```
__________________ test_each_stored_check_logs_every_verdict ___________________
<scratch>/voc-datalake/lambda/shared/test/test_model_check.py:686: in test_each_stored_check_logs_every_verdict
    assert logger.info.call_args.kwargs['extra']['models'] == {
E   AssertionError: assert {'global.anth...: 'no_quota'}} == {'global.anth...: 'no_quota'}}
E     
E     Differing items:
E     {'global.anthropic.claude-opus-5-5': {'status': 'available'}} != {'global.anthropic.claude-opus-5-5': {'status': 'available', 'read': 'available'}}
E     {'global.anthropic.claude-haiku-5-5': {'status': 'no_quota'}} != {'global.anthropic.claude-haiku-5-5': {'status': 'no_quota', 'read': 'no_quota'}}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_each_stored_check_logs_every_verdict
============================== 1 failed in 1.55s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_each_stored_check_logs_every_verdict
============================== 1 passed in 1.55s ===============================
```

```
============================== 1 passed in 1.53s ===============================
```

```
============================== 1 passed in 1.48s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.618.00 (which models the deployment can call: the stored check, S1)'s rules, the one the break above breaks (each check's log no longer holds each model's read).
- **real_path**: it drives the product's own code (model_check.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree febaa49f at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
