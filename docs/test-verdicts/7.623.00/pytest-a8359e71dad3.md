---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_model_config_check.py::test_a_failed_read_keeps_the_verdicts_last_read
digest: 4d9c1b33accc8fc360209dc9650c0e35e848f9f8715e388d189dacb6753858e8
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_config_check.py::test_a_failed_read_keeps_the_verdicts_last_read
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

A failed read of the check forgets the verdicts last read, so every model becomes usable. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_config.py
+++ b/voc-datalake/lambda/shared/model_config.py
@@ -888,1 +888,1 @@
-    return _LAST_CHECK.get("verdicts")
+    return _LAST_CHECK.get("verdicts") if read else None
```

## Red

```
_______________ test_a_failed_read_keeps_the_verdicts_last_read ________________
<scratch>/voc-datalake/lambda/shared/test/test_model_config_check.py:210: in test_a_failed_read_keeps_the_verdicts_last_read
    assert get_active_model_id('enrichment') == HAIKU45  # (the row exists: never "no check yet")
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 'global.anthr...ude-haiku-5-5' == 'global.anthr...20251001-v1:0'
E     
E     - global.anthropic.claude-haiku-4-5-20251001-v1:0
E     ?                               ^  --------------
E     + global.anthropic.claude-haiku-5-5
E     ?                               ^
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_config_check.py::test_a_failed_read_keeps_the_verdicts_last_read
============================== 1 failed in 1.77s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_config_check.py::test_a_failed_read_keeps_the_verdicts_last_read
============================== 1 passed in 2.83s ===============================
```

```
============================== 1 passed in 1.50s ===============================
```

```
============================== 1 passed in 1.54s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (a failed read of the check forgets the verdicts last read, so every model becomes usable).
- **real_path**: it drives the product's own code (model_config.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
