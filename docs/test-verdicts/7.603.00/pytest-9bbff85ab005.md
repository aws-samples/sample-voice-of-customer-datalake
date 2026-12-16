---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_counters.py::test_a_stream_mapping_not_live_refuses_before_any_read_or_write
digest: 35783b8c492ab264ef9ca2b094e520517266d69f75d36b9566f03b880a99fb1a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 4e6665101
tree: dea781a20f03d71a6bbe4a5bca865bad5ade2515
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_counters.py::test_a_stream_mapping_not_live_refuses_before_any_read_or_write
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A stream mapping that is not live no longer refuses, so the rebuild runs and writes with the stream possibly holding records. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_counters.py
+++ b/voc-datalake/scripts/workspaces/migration_counters.py
@@ -193,2 +193,2 @@
-    if not mappings:
-        return {'status': REFUSED, 'reason': STREAM_MAPPING_NOT_LIVE}
+    if False:  # voc-eval2 break
+        return {'status': REFUSED, 'reason': STREAM_MAPPING_NOT_LIVE}
```

## Red

```
_______ test_a_stream_mapping_not_live_refuses_before_any_read_or_write ________
<scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py:167: in test_a_stream_mapping_not_live_refuses_before_any_read_or_write
    assert _rebuild(counters, tables, mappings=False) == {'status': 'refused', 'reason': 'stream_mapping_not_live'}
E   AssertionError: assert {'status': 'r...ift_rows': 53} == {'status': 'r...ing_not_live'}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'refused'}
E     Left contains 3 more items:
E     {'drift': ['category_sentiment',
E                'daily_category',
E                'daily_profile_length',...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_a_stream_mapping_not_live_refuses_before_any_read_or_write
============================== 1 failed in 1.54s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_a_stream_mapping_not_live_refuses_before_any_read_or_write
============================== 1 passed in 1.09s ===============================
```

```
============================== 1 passed in 1.11s ===============================
```

```
============================== 1 passed in 0.61s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a stream mapping that is not live no longer refuses, so the rebuild runs and writes with the stream possibly holding records.).
- **real_path**: it drives the product's own code (migration_counters.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _rebuild(..., mappings=False) == {'status': 'refused', 'reason': 'stream_mapping_not_live'} fails: the answer is ready with a summary
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree dea781a2 at 4e6665101 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
