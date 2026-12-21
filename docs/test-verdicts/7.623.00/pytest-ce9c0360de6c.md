---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_model_pick.py::test_the_fixtures_ranks_are_the_allowlists
digest: 55911569385fe3f846dcdc358ee95f79276e1d03e0da44c36424ac0aeaaf1ca4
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_pick.py::test_the_fixtures_ranks_are_the_allowlists
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

The fable models are filed under a line named `fable-x`, so their ranks no longer match the allowlists. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_config.py
+++ b/voc-datalake/lambda/shared/model_config.py
@@ -302,1 +302,1 @@
-        "line": "fable",
+        "line": "fable-x",
```

## Red

```
__________________ test_the_fixtures_ranks_are_the_allowlists __________________
<scratch>/voc-datalake/lambda/shared/test/test_model_pick.py:33: in test_the_fixtures_ranks_are_the_allowlists
    assert FIXTURE_RANKED == RANKED
E   AssertionError: assert {'global.anth...pus', 1), ...} == {'global.anth...net', 1), ...}
E     
E     Omitting 13 identical items, use -vv to show
E     Differing items:
E     {'global.anthropic.claude-fable-5-2': ('fable', 1)} != {'global.anthropic.claude-fable-5-2': ('fable-x', 1)}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_pick.py::test_the_fixtures_ranks_are_the_allowlists
============================== 1 failed in 1.24s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_pick.py::test_the_fixtures_ranks_are_the_allowlists
============================== 1 passed in 1.34s ===============================
```

```
============================== 1 passed in 1.23s ===============================
```

```
============================== 1 passed in 1.24s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (the fable models are filed under a line named `fable-x`, so their ranks no longer match the allowlists).
- **real_path**: it drives the product's own code (model_config.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
