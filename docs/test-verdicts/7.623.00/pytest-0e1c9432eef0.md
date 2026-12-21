---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_model_config_check.py::test_an_unknown_surface_is_counted_under_the_default_an_alarm_reads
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_config_check.py::test_an_unknown_surface_is_counted_under_the_default_an_alarm_reads
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

A count for an unknown surface is recorded under that name instead of the default surface its alarm reads. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_config.py
+++ b/voc-datalake/lambda/shared/model_config.py
@@ -613,1 +613,1 @@
-            "Surface": surface if surface in SURFACE_DEFAULTS else DEFAULT_SURFACE, metric: 1,
+            "Surface": surface, metric: 1,
```

## Red

```
_____ test_an_unknown_surface_is_counted_under_the_default_an_alarm_reads ______
<scratch>/voc-datalake/lambda/shared/test/test_model_config_check.py:438: in test_an_unknown_surface_is_counted_under_the_default_an_alarm_reads
    assert _counts(capsys) == [(model_config.MODEL_REFUSED_METRIC, model_config.DEFAULT_SURFACE)]
E   AssertionError: assert [('ModelRefus...urface_name')] == [('ModelRefused', 'default')]
E     
E     At index 0 diff: ('ModelRefused', 'a_computed_surface_name') != ('ModelRefused', 'default')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_config_check.py::test_an_unknown_surface_is_counted_under_the_default_an_alarm_reads
============================== 1 failed in 1.29s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_config_check.py::test_an_unknown_surface_is_counted_under_the_default_an_alarm_reads
============================== 1 passed in 1.27s ===============================
```

```
============================== 1 passed in 1.29s ===============================
```

```
============================== 1 passed in 1.30s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (a count for an unknown surface is recorded under that name instead of the default surface its alarm reads).
- **real_path**: it drives the product's own code (model_config.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
