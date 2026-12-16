---
item: 7.608.00
test: voc-datalake/lambda/engineering/orchestration/test/test_orchestration_bundle_drift.py::test_every_shipped_bundle_is_its_sources_compiled_byte_for_byte
digest: dedf2ec95d3d3729a79b20da1b05fd334af414cdef18a37bf48a7041fd8bcc76
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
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

The engineering model plan's part B, the plan check (train 61; voc-lead's 17:49: option P, the plan as a record, at most two returns to the planner, then a person).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/orchestration/test/test_orchestration_bundle_drift.py::test_every_shipped_bundle_is_its_sources_compiled_byte_for_byte
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

The Lambdas' shipped bundle says the plan reviewer's role rule differently from a fresh compile (a requirement with no task is a note, not blocking); no break marker is possible in .json. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/orchestration_bundle.json
+++ b/voc-datalake/lambda/shared/orchestration_bundle.json
@@ -1593,1 +1593,1 @@
-   "purpose": "Reviews the planner's plan against the issue or the PRD before any build; a requirement with no task is blocking.",
+   "purpose": "Reviews the planner's plan against the issue or the PRD before any build; a requirement with no task is a note.",
```

## Red

```
_______ test_every_shipped_bundle_is_its_sources_compiled_byte_for_byte ________
<scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_bundle_drift.py:66: in test_every_shipped_bundle_is_its_sources_compiled_byte_for_byte
    assert _drift(compiled, shipped) == []
E   AssertionError: assert ['lambda/shar..._bundle.json'] == []
E     
E     Left contains one more item: 'lambda/shared/orchestration_bundle.json'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_bundle_drift.py::test_every_shipped_bundle_is_its_sources_compiled_byte_for_byte
============================== 1 failed in 0.36s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_bundle_drift.py::test_every_shipped_bundle_is_its_sources_compiled_byte_for_byte
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.33s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (the Lambdas' shipped bundle says the plan reviewer's role rule differently from a fresh compile (a requirement with no task is a note, not blocking); no break marker is possible in .json).
- **real_path**: it drives the product's own code (orchestration_bundle.json) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _drift(compiled, shipped) == [] fails with ['lambda/shared/orchestration_bundle.json'] (in the test function).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
