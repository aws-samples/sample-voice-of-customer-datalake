---
item: 7.615.00
test: voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py::test_a_failures_message_reaches_no_log_line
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py::test_a_failures_message_reaches_no_log_line
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

C4 the failure log keeps the message (my pre-judge's break t615d2b2 c4b). In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/kiro_models_run.py
+++ b/voc-datalake/lambda/engineering/runtime/kiro_models_run.py
@@ -209,2 +209,2 @@
-                       extra={'listing': state.id, 'error_type': type(error).__name__})
-        if not held.written:
+                       extra={'listing': state.id, 'error_type': type(error).__name__, 'error': str(error)})
+        if not held.written:
```

## Red

```
_________________ test_a_failures_message_reaches_no_log_line __________________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py:293: in test_a_failures_message_reaches_no_log_line
    assert (answer, [CANARY[start:start + 5] for start in range(len(CANARY) - 4)
E   AssertionError: assert ({'outcome': ...'canar', ...]) == ({'outcome': 'failed'}, [])
E     
E     At index 1 diff: ['kiro-', 'iro-c', 'ro-ca', 'o-can', '-cana', 'canar', 'anary', 'nary-', 'ary-7', 'ry-7Q', 'y-7Qw', '-7Qw2', '7Qw2L', 'Qw2Lp', 'w2Lp9', '2Lp9Z', 'Lp9Zx', 'p9ZxV', '9ZxV4', 'ZxV4t', 'xV4tR', 'V4tR8', '4tR8m', 'tR8mN', 'R8mN3', '8mN3b', 'mN3bH', 'N3bH6'] != []
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py::test_a_failures_message_reaches_no_log_line
============================== 1 failed in 0.58s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py::test_a_failures_message_reaches_no_log_line
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (c4 the failure log keeps the message (my pre-judge's break t615d2b2 c4b)).
- **real_path**: it drives the product's own code (kiro_models_run.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
