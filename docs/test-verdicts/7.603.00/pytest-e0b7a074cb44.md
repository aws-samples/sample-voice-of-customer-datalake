---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_counters.py::test_a_stream_not_drained_or_not_read_refuses_before_any_read_or_write[False-stream_not_drained]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_counters.py::test_a_stream_not_drained_or_not_read_refuses_before_any_read_or_write[False-stream_not_drained]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A stream read as not drained no longer refuses, so the rebuild runs and writes while records still wait. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_counters.py
+++ b/voc-datalake/scripts/workspaces/migration_counters.py
@@ -197,2 +197,2 @@
-    if not stream_drained:
-        return {'status': REFUSED, 'reason': STREAM_NOT_DRAINED}
+    if False:  # voc-eval2 break
+        return {'status': REFUSED, 'reason': STREAM_NOT_DRAINED}
```

## Red

```
_ test_a_stream_not_drained_or_not_read_refuses_before_any_read_or_write[False-stream_not_drained] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py:113: in test_a_stream_not_drained_or_not_read_refuses_before_any_read_or_write
    assert answer == {'status': 'refused', 'reason': reason}
E   AssertionError: assert {'status': 'r...ift_rows': 53} == {'status': 'r..._not_drained'}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'refused'}
E     Left contains 3 more items:
E     {'drift': ['category_sentiment',
E                'daily_category',
E                'daily_profile_length',...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_a_stream_not_drained_or_not_read_refuses_before_any_read_or_write[False-stream_not_drained]
============================== 1 failed in 0.67s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_a_stream_not_drained_or_not_read_refuses_before_any_read_or_write[False-stream_not_drained]
============================== 1 passed in 0.79s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.79s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a stream read as not drained no longer refuses, so the rebuild runs and writes while records still wait.).
- **real_path**: it drives the product's own code (migration_counters.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert answer == {'status': 'refused', 'reason': 'stream_not_drained'} fails: the answer is a ready dict with a summary
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
