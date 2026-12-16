---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_with_every_source_there_nothing_is_named
digest: 45f3377a8b87f7cafcc01ceec271acbb923cc7c14ef7c48665ef9e3b955e77a0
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_with_every_source_there_nothing_is_named
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The object half's report shows the gone counts and names even when no source is gone, so a run where every source is there still names something. (Refitted on the carried tree: _objects_shown gained the labels_unread line between the names and the condition; the pre-judge broke the same rule before the line moved.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4351,1 +4351,1 @@
-               if found['gone'] else {}),
+               if True else {}),  # voc-eval2 break
```

## Red

```
________________ test_with_every_source_there_nothing_is_named _________________
<scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py:81: in test_with_every_source_there_nothing_is_named
    assert not {'objects_gone', 'objects_gone_named', 'objects_expired'} & set(report)
E   AssertionError: assert not ({'objects_expired', 'objects_gone', 'objects_gone_named'} & {'applied', 'checked_at', 'dry_run', 'objects_gone', 'objects_gone_named', 'operator', ...})
E    +  where {'applied', 'checked_at', 'dry_run', 'objects_gone', 'objects_gone_named', 'operator', ...} = set({'status': 'ready', 'step': 'delta-gone', 'applied': True, 'checked_at': '2026-12-15T12:00:01.222274+00:00', ...})
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_with_every_source_there_nothing_is_named
============================== 1 failed in 1.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_with_every_source_there_nothing_is_named
============================== 1 passed in 1.19s ===============================
```

```
============================== 1 passed in 1.32s ===============================
```

```
============================== 1 passed in 1.31s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the object half's report shows the gone counts and names even when no source is gone, so a run where every source is there still names something. (Refitted on the carried tree: _objects_shown gained the labels_unread line between the names and the condition; the pre-judge broke the same rule before the line moved.)).
- **real_path**: it drives the product's own code (migrate_copy.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert not {'objects_gone', 'objects_gone_named', 'objects_expired'} & set(report) fails: objects_gone ({}) and objects_gone_named ([]) are in the report
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
