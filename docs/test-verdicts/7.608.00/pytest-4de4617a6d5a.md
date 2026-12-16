---
item: 7.608.00
test: voc-datalake/lambda/engineering/orchestration/test/test_orchestration_bundle_drift.py::test_a_source_changed_without_its_bundles_is_drift_of_every_copy_it_reaches[_shared/PLATFORM_RULES.md]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/orchestration/test/test_orchestration_bundle_drift.py::test_a_source_changed_without_its_bundles_is_drift_of_every_copy_it_reaches[_shared/PLATFORM_RULES.md]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

The compiler reads the repository's PLATFORM_RULES.md whatever root it is given, so a rule added to the platform rules under that root reaches no compiled copy and ships unseen. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/orchestration/compile.py
+++ b/voc-datalake/lambda/engineering/orchestration/compile.py
@@ -135,1 +135,1 @@
-                   platform_rules=(root / '_shared' / 'PLATFORM_RULES.md').read_text(encoding='utf-8'),
+                   platform_rules=(ROOT / '_shared' / 'PLATFORM_RULES.md').read_text(encoding='utf-8'),  # voc-eval2 break
```

## Red

```
_ test_a_source_changed_without_its_bundles_is_drift_of_every_copy_it_reaches[_shared/PLATFORM_RULES.md] _
<scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_bundle_drift.py:101: in test_a_source_changed_without_its_bundles_is_drift_of_every_copy_it_reaches
    assert kiro == {f'{KIRO_DIR}/{p.name}' for p in (root / KIRO_DIR).glob('*.json')}
E   AssertionError: assert set() == {'kiro-agents...er.json', ...}
E     
E     Extra items in the right set:
E     'kiro-agents/committer.json'
E     'kiro-agents/understander.json'
E     'kiro-agents/commit-reviewer.json'
E     'kiro-agents/gate-runner.json'
E     'kiro-agents/pr-author.json'...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_bundle_drift.py::test_a_source_changed_without_its_bundles_is_drift_of_every_copy_it_reaches[_shared/PLATFORM_RULES.md]
============================== 1 failed in 0.46s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_bundle_drift.py::test_a_source_changed_without_its_bundles_is_drift_of_every_copy_it_reaches[_shared/PLATFORM_RULES.md]
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

```
============================== 1 passed in 0.43s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (the compiler reads the repository's PLATFORM_RULES.md whatever root it is given, so a rule added to the platform rules under that root reaches no compiled copy and ships unseen).
- **real_path**: it drives the product's own code (compile.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert {BUNDLE_FILE, 'lambda/shared/orchestration_bundle.json'} <= set(drift) fails (or, if the source digest still moves the bundles, assert kiro == {every Kiro agent} fails); both in the test function, after the precondition assert _drift(...) == [] passes.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
