---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_gone_labels.py::test_a_run_of_another_source_never_erases
digest: 575fff54a97fa9288d113bd46b2a9fa6558d88788bc68796ce0e16034dc4c92d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_gone_labels.py::test_a_run_of_another_source_never_erases
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The folder check is dropped from rule B (each run taken as sweeping every folder), so a run of another source covers the key. (Refitted on the carried tree: The run list is now whole[0] (read lazily in kind()) and copied() caches the newest version; the pre-judge broke the same rule before the line moved.) In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/gone_labels.py
+++ b/voc-datalake/lambda/shared/gone_labels.py
@@ -211,2 +211,1 @@
-        if any(item['key'].startswith(run.prefixes) for run in whole[0]) and run_covering(
-                whole[0], item['key'], copied(item['key'])):
+        if whole[0] and run_covering([SourceRun(('',), run.started, run.cover) for run in whole[0]], item['key'], copied(item['key'])):  # voc-eval2 break
```

## Red

```
__________________ test_a_run_of_another_source_never_erases ___________________
<scratch>/voc-datalake/lambda/shared/test/test_gone_labels.py:110: in test_a_run_of_another_source_never_erases
    assert _label([{'family': 'raw', 'key': RAW}], runs=[other])[0]['kind'] == NO_TOMBSTONE
E   AssertionError: assert 'erased' == 'gone (no tombstone)'
E     
E     - gone (no tombstone)
E     + erased
FAILED <scratch>/voc-datalake/lambda/shared/test/test_gone_labels.py::test_a_run_of_another_source_never_erases
============================== 1 failed in 0.44s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_gone_labels.py::test_a_run_of_another_source_never_erases
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the folder check is dropped from rule B (each run taken as sweeping every folder), so a run of another source covers the key. (Refitted on the carried tree: The run list is now whole[0] (read lazily in kind()) and copied() caches the newest version; the pre-judge broke the same rule before the line moved.)).
- **real_path**: it drives the product's own code (gone_labels.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _label([{'family': 'raw', 'key': RAW}], runs=[other])[0]['kind'] == NO_TOMBSTONE fails: erased
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
