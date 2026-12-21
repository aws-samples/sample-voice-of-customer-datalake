---
item: 7.623.00
test: voc-datalake/lambda/api/test/test_settings_model_pickers.py::test_a_member_sees_what_a_pick_falls_to_never_why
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_settings_model_pickers.py::test_a_member_sees_what_a_pick_falls_to_never_why
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

A member, not only an admin, is told why a pick falls back. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -617,1 +617,1 @@
-    if admin:  # (the row unread: the kept verdicts failed it, said so)
+    if True:  # (the row unread: the kept verdicts failed it, said so)
```

## Red

```
______________ test_a_member_sees_what_a_pick_falls_to_never_why _______________
<scratch>/voc-datalake/lambda/api/test/test_settings_model_pickers.py:140: in test_a_member_sees_what_a_pick_falls_to_never_why
    assert _surface(payload, 'memory').get('fallback') == {'from': HAIKU55, 'to': HAIKU45}
E   AssertionError: assert {'from': 'glo...his account.'} == {'from': 'glo...0251001-v1:0'}
E     
E     Omitting 2 identical items, use -vv to show
E     Left contains 1 more item:
E     {'why': 'The tokens-per-minute quota for this model is 0 in this account.'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_settings_model_pickers.py::test_a_member_sees_what_a_pick_falls_to_never_why
============================== 1 failed in 1.96s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_settings_model_pickers.py::test_a_member_sees_what_a_pick_falls_to_never_why
============================== 1 passed in 1.82s ===============================
```

```
============================== 1 passed in 1.98s ===============================
```

```
============================== 1 passed in 1.91s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (a member, not only an admin, is told why a pick falls back).
- **real_path**: it drives the product's own code (settings_handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
