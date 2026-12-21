---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_model_check_alarm.py::test_the_refusal_alarms_cover_every_surface_once_at_most_ten_an_alarm
digest: 6a95a1c3c5a91e88350b6c8a2b033267cad459fd446025013a98ffb650674694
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_check_alarm.py::test_the_refusal_alarms_cover_every_surface_once_at_most_ten_an_alarm
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

The refusal alarms overlap and exceed ten surfaces each, so some surfaces are covered twice. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/ops_alerts.py
+++ b/voc-datalake/lambda/shared/ops_alerts.py
@@ -449,1 +449,1 @@
-    return [items[start:start + MAX_METRICS_PER_ALARM] for start in range(0, len(items), MAX_METRICS_PER_ALARM)]
+    return [items[start:start + MAX_METRICS_PER_ALARM + 1] for start in range(0, len(items), MAX_METRICS_PER_ALARM)]
```

## Red

```
____ test_the_refusal_alarms_cover_every_surface_once_at_most_ten_an_alarm _____
<scratch>/voc-datalake/lambda/shared/test/test_model_check_alarm.py:40: in test_the_refusal_alarms_cover_every_surface_once_at_most_ten_an_alarm
    assert sorted(covered) == sorted(model_config.SURFACE_DEFAULTS)
E   AssertionError: assert ['agent_orche...default', ...] == ['agent_orche...default', ...]
E     
E     At index 11 diff: 'prototype' != 'utility'
E     Left contains one more item: 'web_reviews_search'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_check_alarm.py::test_the_refusal_alarms_cover_every_surface_once_at_most_ten_an_alarm
============================== 1 failed in 1.34s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_check_alarm.py::test_the_refusal_alarms_cover_every_surface_once_at_most_ten_an_alarm
============================== 1 passed in 1.18s ===============================
```

```
============================== 1 passed in 1.21s ===============================
```

```
============================== 1 passed in 1.32s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (the refusal alarms overlap and exceed ten surfaces each, so some surfaces are covered twice).
- **real_path**: it drives the product's own code (ops_alerts.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
