---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_model_check.py::test_the_stored_checks_verdicts_are_the_call_paths_for_every_kind_of_entry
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_check.py::test_the_stored_checks_verdicts_are_the_call_paths_for_every_kind_of_entry
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

The call path judges each model by its latest raw read instead of its kept status, so a carried verdict is ignored. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_check.py
+++ b/voc-datalake/lambda/shared/model_check.py
@@ -192,1 +192,1 @@
-        return {model_id: status_usable(entry.status) for model_id, entry in self.models.items()}
+        return {model_id: status_usable(entry.read) for model_id, entry in self.models.items()}
```

## Red

```
__ test_the_stored_checks_verdicts_are_the_call_paths_for_every_kind_of_entry __
<scratch>/voc-datalake/lambda/shared/test/test_model_check.py:837: in test_the_stored_checks_verdicts_are_the_call_paths_for_every_kind_of_entry
    assert check.verdicts == verdicts_of(item)
E   AssertionError: assert {'pass': True...s': True, ...} == {'pass': True...': False, ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'list-status': True} != {'list-status': False}
E     {'no-status': True} != {'no-status': False}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_the_stored_checks_verdicts_are_the_call_paths_for_every_kind_of_entry
============================== 1 failed in 1.29s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_the_stored_checks_verdicts_are_the_call_paths_for_every_kind_of_entry
============================== 1 passed in 1.24s ===============================
```

```
============================== 1 passed in 1.37s ===============================
```

```
============================== 1 passed in 1.28s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (the call path judges each model by its latest raw read instead of its kept status, so a carried verdict is ignored).
- **real_path**: it drives the product's own code (model_check.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
