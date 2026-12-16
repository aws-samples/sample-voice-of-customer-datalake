---
item: 7.598.00
test: voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py::test_question_13s_note_still_describes_the_code
digest: 2bfd20101fe4cdfe8af4c4c3619fae844083aa1028a907ea6109f2c4105eb0e7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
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

The global MCP endpoint stops withholding agents_run from a token routed into a workspace. In the scratch tree:.

```diff
diff --git a/voc-datalake/lambda/api/mcp_global_handler.py b/voc-datalake/lambda/api/mcp_global_handler.py
--- a/voc-datalake/lambda/api/mcp_global_handler.py
+++ b/voc-datalake/lambda/api/mcp_global_handler.py
@@ -459,7 +459,7 @@
 #: to the agents API too, where a delegated caller writes nothing and no run starts (shared/agents_gate.py,
 #: agents_handler.py ``RUNS_NOT_IN_WORKSPACE``), so ``agents_run`` would always be refused. Its ``agents_list`` is the
 #: workspace's own agents. The engineering tools: ``engineering_offered``.
-NOT_OFFERED_TO_A_WORKSPACE_TOKEN: Final = frozenset({'agents_run'})
+NOT_OFFERED_TO_A_WORKSPACE_TOKEN: Final = frozenset()  # voc-eval2 break
 REFUSED_INSIDE_A_WORKSPACE: Final = ('{tool} is not available to a token made inside a workspace: agent runs are not '
                                     'open in a workspace yet, so no token can start one there')
 #: An engineering tool for a token made in another workspace than the engineering agents' (3g3-c slice 3b).
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py F           [100%]
voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py:77: in test_question_13s_note_still_describes_the_code
E   AssertionError: assert 'agents_run' in frozenset()
E    +  where frozenset() = mcp_global_handler.NOT_OFFERED_TO_A_WORKSPACE_TOKEN
FAILED voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py::test_question_13s_note_still_describes_the_code
========================= 1 failed, 1 warning in 0.39s =========================
```

## Green

After `mcp_global_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py .           [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py .           [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py .           [100%]
========================= 1 passed, 1 warning in 0.36s =========================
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
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at a6d0f373d, tree a760b4aa), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
