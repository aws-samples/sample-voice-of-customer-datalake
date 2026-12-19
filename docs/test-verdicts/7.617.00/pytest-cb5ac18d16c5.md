---
item: 7.617.00
test: voc-datalake/lambda/engineering/test/test_readiness_models.py::test_with_the_setting_off_or_a_roles_own_choice_the_line_is_as_before
digest: 66dad2ecb296923360cd573b92079550d4dbf0e09d14f020dda9f644e43e72c4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_readiness_models.py::test_with_the_setting_off_or_a_roles_own_choice_the_line_is_as_before
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through the 18:49 Kiro pins applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The listed Fable is placed above a role's own choice on readiness's Kiro line. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -1415,1 +1415,1 @@
-    model = kiro_model(choice, chosen=True) if choice else seat or kiro_model(card)
+    model = seat or (kiro_model(choice, chosen=True) if choice else kiro_model(card))
```

## Red

```
____ test_with_the_setting_off_or_a_roles_own_choice_the_line_is_as_before _____
<scratch>/voc-datalake/lambda/engineering/test/test_readiness_models.py:96: in test_with_the_setting_off_or_a_roles_own_choice_the_line_is_as_before
    assert 'Models on Kiro: hunter claude-opus-5.5.' in _kiro_line(_ON, _LISTED, {'hunter': 'opus'})
E   assert 'Models on Kiro: hunter claude-opus-5.5.' in "The key is stored; no image of this language in this deployment has said which kiro-cli it holds. Models on Kiro: hun.... Kiro checks each when the step's session starts: a model it cannot use on this account stops that step for a person."
E    +  where "The key is stored; no image of this language in this deployment has said which kiro-cli it holds. Models on Kiro: hun.... Kiro checks each when the step's session starts: a model it cannot use on this account stops that step for a person." = _kiro_line(Setting(on=True, by=None, at=None), ['claude-opus-5.5', 'claude-fable-5.2', 'claude-sonnet-5.5'], {'hunter': 'opus'})
FAILED <scratch>/voc-datalake/lambda/engineering/test/test_readiness_models.py::test_with_the_setting_off_or_a_roles_own_choice_the_line_is_as_before
============================== 1 failed in 1.19s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/test/test_readiness_models.py::test_with_the_setting_off_or_a_roles_own_choice_the_line_is_as_before
============================== 1 passed in 1.16s ===============================
```

```
============================== 1 passed in 1.19s ===============================
```

```
============================== 1 passed in 1.28s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the listed Fable is placed above a role's own choice on readiness's Kiro line).
- **real_path**: it drives the product's own code (readiness.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion or expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
