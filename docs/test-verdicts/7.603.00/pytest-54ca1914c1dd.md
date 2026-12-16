---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_stream_reads_drained_only_when_every_point_is_under_the_bound_or_there_is_none
digest: cd49f2cd0f8877c3b377bcd8ee74e288a397983991d35f0c67bde1585533743f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_stream_reads_drained_only_when_every_point_is_under_the_bound_or_there_is_none
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A point exactly at the 30 s bound counts as caught up, so the drained rule is no longer strictly under the bound. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_counters.py
+++ b/voc-datalake/scripts/workspaces/migration_counters.py
@@ -88,1 +88,1 @@
-    return all(point < DRAINED_BELOW_MS for point in points)
+    return all(point <= DRAINED_BELOW_MS for point in points)  # voc-eval2 break
```

## Red

```
_ test_the_stream_reads_drained_only_when_every_point_is_under_the_bound_or_there_is_none _
<scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py:135: in test_the_stream_reads_drained_only_when_every_point_is_under_the_bound_or_there_is_none
    assert counters.drained([0.0, 30_000.0]) is False
E   AssertionError: assert True is False
E    +  where True = <function drained at 0xe418f55e78a0>([0.0, 30000.0])
E    +    where <function drained at 0xe418f55e78a0> = <module 'migration_counters' from '<scratch>/voc-datalake/scripts/workspaces/migration_counters.py'>.drained
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_stream_reads_drained_only_when_every_point_is_under_the_bound_or_there_is_none
============================== 1 failed in 0.64s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_stream_reads_drained_only_when_every_point_is_under_the_bound_or_there_is_none
============================== 1 passed in 0.60s ===============================
```

```
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a point exactly at the 30 s bound counts as caught up, so the drained rule is no longer strictly under the bound.).
- **real_path**: it drives the product's own code (migration_counters.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert counters.drained([0.0, 30_000.0]) is False fails: it is True
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
