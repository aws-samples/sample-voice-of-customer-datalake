---
item: 7.607.00
test: voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_effort.py::test_the_bundle_the_lambdas_serve_holds_the_cards_efforts
digest: 50eaeb4ee37a7a4a3f96a7120540894b67403ad7f56d7c9f210b1941661b9f01
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: f2bcc5d58
tree: a3204a8a3c9d94e093da64173607d95932edfc45
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering model plan (the owner's item of 2026-12-14; train 61, voc-lead's 13:51 and 14:11).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_effort.py::test_the_bundle_the_lambdas_serve_holds_the_cards_efforts
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

The served bundle (lambda/shared/orchestration_bundle.json) gives the agent "id": "hunter", effort medium instead of its card high (JSON: no voc-eval2 marker is possible in a .json line.) In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/orchestration_bundle.json
+++ b/voc-datalake/lambda/shared/orchestration_bundle.json
@@ -404,9 +404,9 @@
-     "read_issue",
-     "read_skill",
-     "report_progress",
-     "save_checkpoint",
-     "finish"
-    ],
-    "model": "global.anthropic.claude-opus-5-5",
-    "harness": "converse",
-    "effort": "high"
+     "read_issue",
+     "read_skill",
+     "report_progress",
+     "save_checkpoint",
+     "finish"
+    ],
+    "model": "global.anthropic.claude-opus-5-5",
+    "harness": "converse",
+    "effort": "medium"
```

## Red

```
__________ test_the_bundle_the_lambdas_serve_holds_the_cards_efforts ___________
<scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_effort.py:76: in test_the_bundle_the_lambdas_serve_holds_the_cards_efforts
    assert {role: effort for role, effort in shipped.items() if effort} == {
E   AssertionError: assert {'hunter': 'm...: 'high', ...} == {'coordinator...: 'high', ...}
E     
E     Omitting 5 identical items, use -vv to show
E     Differing items:
E     {'hunter': 'medium'} != {'hunter': 'high'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_effort.py::test_the_bundle_the_lambdas_serve_holds_the_cards_efforts
============================== 1 failed in 0.35s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_effort.py::test_the_bundle_the_lambdas_serve_holds_the_cards_efforts
============================== 1 passed in 0.35s ===============================
```

```
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.33s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (the served bundle (lambda/shared/orchestration_bundle.json) gives the agent "id": "hunter", effort medium instead of its card high (JSON: no voc-eval2 marker is possible in a .json line.)).
- **real_path**: it drives the product's own code (orchestration_bundle.json) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert {role: effort ...} == {"coordinator": "high", ...}, in the test function.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
