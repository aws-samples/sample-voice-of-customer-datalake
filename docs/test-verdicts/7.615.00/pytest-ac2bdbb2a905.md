---
item: 7.615.00
test: voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_kiro.py::test_the_shipped_bundles_hold_the_cards_kiro_defaults[served]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_kiro.py::test_the_shipped_bundles_hold_the_cards_kiro_defaults[served]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

The served bundle's mapper names another Kiro main than its card's. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/orchestration_bundle.json
+++ b/voc-datalake/lambda/shared/orchestration_bundle.json
@@ -76,7 +76,7 @@
-   "kiro": {
-    "main": "claude-haiku-5.5",
-    "backup": "claude-sonnet-5.5"
-   },
-   "skill": {
-    "schema": "voc-skill/1",
-    "name": "mapper",
+   "kiro": {
+    "main": "claude-opus-5.5",
+    "backup": "claude-sonnet-5.5"
+   },
+   "skill": {
+    "schema": "voc-skill/1",
+    "name": "mapper",
```

## Red

```
________ test_the_shipped_bundles_hold_the_cards_kiro_defaults[served] _________
<scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_kiro.py:54: in test_the_shipped_bundles_hold_the_cards_kiro_defaults
    assert _kiro(json.loads(path.read_text(encoding='utf-8'))['agents']) == TABLE
E   AssertionError: assert {'mapper': ('...us-5.5'), ...} == {'coordinator...et-5.5'), ...}
E     
E     Omitting 12 identical items, use -vv to show
E     Differing items:
E     {'mapper': ('claude-opus-5.5', 'claude-sonnet-5.5')} != {'mapper': ('claude-haiku-5.5', 'claude-sonnet-5.5')}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_kiro.py::test_the_shipped_bundles_hold_the_cards_kiro_defaults[served]
============================== 1 failed in 1.43s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_kiro.py::test_the_shipped_bundles_hold_the_cards_kiro_defaults[served]
============================== 1 passed in 1.47s ===============================
```

```
============================== 1 passed in 1.48s ===============================
```

```
============================== 1 passed in 1.40s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (the served bundle's mapper names another Kiro main than its card's).
- **real_path**: it drives the product's own code (orchestration_bundle.json) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its `==` gets the mapper's main as claude-opus-5.5.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
