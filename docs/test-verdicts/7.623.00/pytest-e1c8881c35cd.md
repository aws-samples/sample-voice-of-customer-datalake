---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_model_check.py::test_a_transient_read_keeps_the_last_verdict_once_then_fails_open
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

The pickers' API, the model resolution and every model call read 7.618.00's model check: the lists hold only the models the deployment can call, and the data path is never refused by the check, only…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_check.py::test_a_transient_read_keeps_the_last_verdict_once_then_fails_open
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

A transient read that carries the last verdict is not marked as carried, so the old verdict is kept indefinitely instead of once before failing open. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_check.py
+++ b/voc-datalake/lambda/shared/model_check.py
@@ -236,1 +236,1 @@
-        return Entry(family=family, status=before.status, read=read, carried=True, **_history(before, before_at))
+        return Entry(family=family, status=before.status, read=read, carried=False, **_history(before, before_at))
```

## Red

```
______ test_a_transient_read_keeps_the_last_verdict_once_then_fails_open _______
<scratch>/voc-datalake/lambda/shared/test/test_model_check.py:159: in test_a_transient_read_keeps_the_last_verdict_once_then_fails_open
    assert (kept.passes, kept.read, kept.carried) == (True, 'throttled', True)
E   AssertionError: assert (True, 'throttled', False) == (True, 'throttled', True)
E     
E     At index 2 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_a_transient_read_keeps_the_last_verdict_once_then_fails_open
============================== 1 failed in 1.53s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_a_transient_read_keeps_the_last_verdict_once_then_fails_open
============================== 1 passed in 1.71s ===============================
```

```
============================== 1 passed in 1.54s ===============================
```

```
============================== 1 passed in 1.57s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (a transient read that carries the last verdict is not marked as carried, so the old verdict is kept indefinitely instead of once before failing open).
- **real_path**: it drives the product's own code (model_check.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
