---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_whole_source_erasure_names_a_raw_source_erased_only_when_it_ran_after_the_copy[run-after-the-copy]
digest: ba625108d13be0c8ed0659125b3e242ca6fdad12d6a0f89d82f354f707d0334c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_whole_source_erasure_names_a_raw_source_erased_only_when_it_ran_after_the_copy[run-after-the-copy]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The store's whole-source runs read answers no run, so a raw source erased by a run after the copy is named gone (no tombstone). In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -5194,1 +5194,1 @@
-        source_erasure_runs=lambda: gone_labels.source_runs(aggregates),
+        source_erasure_runs=lambda: [],  # voc-eval2 break
```

## Red

```
_ test_a_whole_source_erasure_names_a_raw_source_erased_only_when_it_ran_after_the_copy[run-after-the-copy] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py:153: in test_a_whole_source_erasure_names_a_raw_source_erased_only_when_it_ran_after_the_copy
    assert _gone(script, world).get('objects_gone_named') == [{'family': 'raw', 'key': RAW_ONE, 'kind': kind}]
E   AssertionError: assert [{'family': '... tombstone)'}] == [{'family': '...d': 'erased'}]
E     
E     At index 0 diff: {'family': 'raw', 'key': 'raw/web/2026/01/01/f1/0123456789abcdef.json', 'kind': 'gone (no tombstone)'} != {'family': 'raw', 'key': 'raw/web/2026/01/01/f1/0123456789abcdef.json', 'kind': 'erased'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_whole_source_erasure_names_a_raw_source_erased_only_when_it_ran_after_the_copy[run-after-the-copy]
============================== 1 failed in 1.08s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_whole_source_erasure_names_a_raw_source_erased_only_when_it_ran_after_the_copy[run-after-the-copy]
============================== 1 passed in 1.05s ===============================
```

```
============================== 1 passed in 1.05s ===============================
```

```
============================== 1 passed in 1.05s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the store's whole-source runs read answers no run, so a raw source erased by a run after the copy is named gone (no tombstone).).
- **real_path**: it drives the product's own code (migrate_copy.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _gone(script, world).get('objects_gone_named') == [{'family': 'raw', 'key': RAW_ONE, 'kind': kind}]
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
