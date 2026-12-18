---
item: 7.615.00
test: voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_kiro.py::test_each_launchable_role_has_the_tables_kiro_main_and_backup
digest: 324871912b371fe84fb4e47e0d89ecc489c12972d57fbbcbf1b7a17c8a6f6a76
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_kiro.py::test_each_launchable_role_has_the_tables_kiro_main_and_backup
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

A card's Kiro backup is dropped from its compiled agent. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/orchestration/compile.py
+++ b/voc-datalake/lambda/engineering/orchestration/compile.py
@@ -178,1 +178,1 @@
-            'allowed_tools': allowed, **({'kiro': dict(kiro)} if kiro else {}), 'skill': record}
+            'allowed_tools': allowed, **({'kiro': {**dict(kiro), 'backup': None}} if kiro else {}), 'skill': record}
```

## Red

```
________ test_each_launchable_role_has_the_tables_kiro_main_and_backup _________
<scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_kiro.py:48: in test_each_launchable_role_has_the_tables_kiro_main_and_backup
    assert _kiro(compile_bundle(load())['agents']) == TABLE
E   AssertionError: assert {'mapper': ('...', None), ...} == {'coordinator...et-5.5'), ...}
E     
E     Differing items:
E     {'fixer': ('claude-sonnet-5.5', None)} != {'fixer': ('claude-sonnet-5.5', 'claude-opus-5.5')}
E     {'committer': ('claude-haiku-5.5', None)} != {'committer': ('claude-haiku-5.5', 'claude-sonnet-5.5')}
E     {'pr-reviewer': ('claude-opus-5.5', None)} != {'pr-reviewer': ('claude-opus-5.5', 'claude-sonnet-5.5')}
E     {'pr-author': ('claude-sonnet-5.5', None)} != {'pr-author': ('claude-sonnet-5.5', 'claude-opus-5.5')}
E     {'coordinator': ('claude-opus-5.5', None)} != {'coordinator': ('claude-opus-5.5', 'claude-sonnet-5.5')}...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_kiro.py::test_each_launchable_role_has_the_tables_kiro_main_and_backup
============================== 1 failed in 1.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_kiro.py::test_each_launchable_role_has_the_tables_kiro_main_and_backup
============================== 1 passed in 1.47s ===============================
```

```
============================== 1 passed in 1.45s ===============================
```

```
============================== 1 passed in 1.46s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (a card's Kiro backup is dropped from its compiled agent).
- **real_path**: it drives the product's own code (compile.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its `==` gets no backups.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
