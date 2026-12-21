---
item: 7.623.00
test: voc-datalake/lambda/api/test/test_settings_model_pickers.py::test_a_check_that_never_ran_is_not_past_its_day
digest: 473f45dc143ef2dc4445ee20324fbb0711171e799c9384d8107c489e87d1c549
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_settings_model_pickers.py::test_a_check_that_never_ran_is_not_past_its_day
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

A check row that never ran is said to be expired. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -686,1 +686,1 @@
-            'expired': model_check.is_expired(check, now=now) if check is not None and check.checked_at is not None
+            'expired': model_check.is_expired(check, now=now) if check is not None
```

## Red

```
_______________ test_a_check_that_never_ran_is_not_past_its_day ________________
<scratch>/voc-datalake/lambda/api/test/test_settings_model_pickers.py:260: in test_a_check_that_never_ran_is_not_past_its_day
    assert {k: payload['model_check'][k] for k in ('this_release', 'checked_at', 'expired', 'under_way')} == {
E   AssertionError: assert {'this_releas...er_way': True} == {'this_releas...er_way': True}
E     
E     Omitting 3 identical items, use -vv to show
E     Differing items:
E     {'expired': True} != {'expired': None}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_settings_model_pickers.py::test_a_check_that_never_ran_is_not_past_its_day
============================== 1 failed in 1.97s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_settings_model_pickers.py::test_a_check_that_never_ran_is_not_past_its_day
============================== 1 passed in 1.88s ===============================
```

```
============================== 1 passed in 1.91s ===============================
```

```
============================== 1 passed in 1.77s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (a check row that never ran is said to be expired).
- **real_path**: it drives the product's own code (settings_handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
