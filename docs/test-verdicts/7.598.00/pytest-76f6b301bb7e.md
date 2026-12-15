---
item: 7.598.00
test: voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py::test_question_13s_note_still_describes_the_code
digest: 9fb4043a7721f2a68c5abef19c6795710e3dbd280f16b3680d1678a0b744be20
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 2245904fa
tree: d96f0bc4e8a5d8a878c17bad9e3ba807f3cfbd9a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's follow-up 4 (12-14, "Yes, all four"): question 13's upgrade note, which the owner's acceptance (2026-12-10 23:23, "1. accept") placed in the release that lifts `run --apply`, is hel…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py::test_question_13s_note_still_describes_the_code
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 63 commit 2245904fa (tree d96f0bc4), the gate's own pinned command. The author's tree was not edited.

## Break

The global MCP endpoint stops withholding agents_run from a token routed into a workspace. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/mcp_global_handler.py
+++ b/voc-datalake/lambda/api/mcp_global_handler.py
@@ -462,1 +462,1 @@
-NOT_OFFERED_TO_A_WORKSPACE_TOKEN: Final = frozenset({'agents_run'})
+NOT_OFFERED_TO_A_WORKSPACE_TOKEN: Final = frozenset()  # voc-eval2 break
```

## Red

```
_______________ test_question_13s_note_still_describes_the_code ________________
<scratch>/voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py:121: in test_question_13s_note_still_describes_the_code
    assert 'agents_run' in mcp_global_handler.NOT_OFFERED_TO_A_WORKSPACE_TOKEN
E   AssertionError: assert 'agents_run' in frozenset()
E    +  where frozenset() = mcp_global_handler.NOT_OFFERED_TO_A_WORKSPACE_TOKEN
FAILED <scratch>/voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py::test_question_13s_note_still_describes_the_code
============================== 1 failed in 0.54s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py::test_question_13s_note_still_describes_the_code
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

## Reasons

- **tests_item**: the test pins one of question 13's held note's rules, the one the break above breaks (the global MCP endpoint stops withholding agents_run from a token routed into a workspace.).
- **real_path**: it drives the product's own code (mcp_global_handler.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert 'agents_run' in mcp_global_handler.NOT_OFFERED_TO_A_WORKSPACE_TOKEN
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
