---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_gone_labels.py::test_the_copys_versions_are_read_only_for_a_key_some_runs_folder_holds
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_gone_labels.py::test_the_copys_versions_are_read_only_for_a_key_some_runs_folder_holds
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The pre-check that some run's folder holds the key is dropped, so the copy's versions are read for any key once any run exists. (Refitted on the carried tree: The run list is now whole[0] (read lazily in kind()); the pre-judge broke the same rule before the line moved.) In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/gone_labels.py
+++ b/voc-datalake/lambda/shared/gone_labels.py
@@ -207,1 +207,1 @@
-        if any(item['key'].startswith(run.prefixes) for run in whole[0]) and run_covering(
+        if whole[0] and run_covering(  # voc-eval2 break
```

## Red

```
____ test_the_copys_versions_are_read_only_for_a_key_some_runs_folder_holds ____
<scratch>/voc-datalake/lambda/shared/test/test_gone_labels.py:148: in test_the_copys_versions_are_read_only_for_a_key_some_runs_folder_holds
    assert read == []
E   AssertionError: assert ['raw/web/202...9abcdef.json'] == []
E     
E     Left contains one more item: 'raw/web/2026/01/01/msg_1/0123456789abcdef.json'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_gone_labels.py::test_the_copys_versions_are_read_only_for_a_key_some_runs_folder_holds
============================== 1 failed in 1.32s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_gone_labels.py::test_the_copys_versions_are_read_only_for_a_key_some_runs_folder_holds
============================== 1 passed in 1.32s ===============================
```

```
============================== 1 passed in 1.28s ===============================
```

```
============================== 1 passed in 1.33s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the pre-check that some run's folder holds the key is dropped, so the copy's versions are read for any key once any run exists. (Refitted on the carried tree: The run list is now whole[0] (read lazily in kind()); the pre-judge broke the same rule before the line moved.)).
- **real_path**: it drives the product's own code (gone_labels.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert read == [] fails: read == [RAW]
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
