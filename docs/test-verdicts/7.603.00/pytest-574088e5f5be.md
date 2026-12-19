---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_gone_labels.py::test_a_run_the_copys_newest_version_does_not_precede_never_erases[a-version-after-the-run]
digest: 9bb098e9d9cd95eac1a4aeb36266c2bb6b307329e6ea78842d32acfa6cff86e5
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_gone_labels.py::test_a_run_the_copys_newest_version_does_not_precede_never_erases[a-version-after-the-run]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The run/newest-version order is flipped, so a run that started before the copy's newest version covers it. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/gone_labels.py
+++ b/voc-datalake/lambda/shared/gone_labels.py
@@ -170,1 +170,1 @@
-    covering = [run for run in runs if source.startswith(run.prefixes) and run.started > copied]
+    covering = [run for run in runs if source.startswith(run.prefixes) and run.started < copied]  # voc-eval2 break
```

## Red

```
_ test_a_run_the_copys_newest_version_does_not_precede_never_erases[a-version-after-the-run] _
<scratch>/voc-datalake/lambda/shared/test/test_gone_labels.py:103: in test_a_run_the_copys_newest_version_does_not_precede_never_erases
    assert label([{'family': 'raw', 'key': RAW}], erased=lambda _labels: {}, runs=lambda: [RUN],
E   AssertionError: assert 'erased' == 'gone (no tombstone)'
E     
E     - gone (no tombstone)
E     + erased
FAILED <scratch>/voc-datalake/lambda/shared/test/test_gone_labels.py::test_a_run_the_copys_newest_version_does_not_precede_never_erases[a-version-after-the-run]
============================== 1 failed in 1.33s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_gone_labels.py::test_a_run_the_copys_newest_version_does_not_precede_never_erases[a-version-after-the-run]
============================== 1 passed in 1.32s ===============================
```

```
============================== 1 passed in 1.46s ===============================
```

```
============================== 1 passed in 1.32s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the run/newest-version order is flipped, so a run that started before the copy's newest version covers it.).
- **real_path**: it drives the product's own code (gone_labels.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert label([{'family': 'raw', 'key': RAW}], erased=lambda _labels: {}, runs=lambda: [RUN],
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
