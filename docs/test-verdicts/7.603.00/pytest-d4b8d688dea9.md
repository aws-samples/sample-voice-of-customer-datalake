---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_refused_walk_whose_reset_faults_keeps_its_names_in_the_report_and_the_verify_refuses
digest: 0c3bcb68d398b5587edf8d8e3163d954cec28eb7132789cc70cd3cc5b081b47d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_refused_walk_whose_reset_faults_keeps_its_names_in_the_report_and_the_verify_refuses
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The refused verdict kept for a run whose reset then faults loses the names of the gone sources. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4196,1 +4196,1 @@
-        judged = {'read': read, 'pages': pages, JUDGED: verdict['reason'], 'gone': verdict['gone'], **shown,
+        judged = {'read': read, 'pages': pages, JUDGED: verdict['reason'], 'gone': verdict['gone'], **shown, 'objects_gone_named': [],  # voc-eval2 break
```

## Red

```
_ test_a_refused_walk_whose_reset_faults_keeps_its_names_in_the_report_and_the_verify_refuses _
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py:87: in test_a_refused_walk_whose_reset_faults_keeps_its_names_in_the_report_and_the_verify_refuses
    assert report.get('objects_gone_named') == [{'family': 'raw', 'key': RAW_ONE, 'kind': NO_TOMBSTONE}]
E   AssertionError: assert [] == [{'family': '... tombstone)'}]
E     
E     Right contains one more item: {'family': 'raw', 'key': 'raw/web/2026/01/01/f1/0123456789abcdef.json', 'kind': 'gone (no tombstone)'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_refused_walk_whose_reset_faults_keeps_its_names_in_the_report_and_the_verify_refuses
============================== 1 failed in 1.07s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_refused_walk_whose_reset_faults_keeps_its_names_in_the_report_and_the_verify_refuses
============================== 1 passed in 1.04s ===============================
```

```
============================== 1 passed in 1.01s ===============================
```

```
============================== 1 passed in 1.01s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the refused verdict kept for a run whose reset then faults loses the names of the gone sources.).
- **real_path**: it drives the product's own code (migrate_copy.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `report['objects_gone_named'] == [...]` fails: [] instead of [{'family': 'raw', 'key': RAW_ONE}]. Status 'error' and judged 'delta_source_gone' still pass.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
