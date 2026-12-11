---
item: 7.216.00
test: voc-datalake/lambda/engineering/knowledge/test/test_notes.py::test_in_a_packages_own_notes_only_a_root_label_is_taken_as_the_package
digest: e60e4f3a64cde40b1fce847e09b01188c39c22163b7fc7cabfaba2776ec55a3b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A mapper's notes go under its task's package: the board's claim names the map's shard, which the brief takes as a plain repository path only (as do the tool server's environment and a continuation's saved brief), and write_notes writes under it whatever package the model types, saying so when it overrides. In the session path a shard's notes labelled the root `.` are its package's own, while a note citing only code outside the package is still dropped. The run's end logs a mapper task whose notes are not under its package's key, every fanned-out package left with no notes of its own, and a package whose notes were all dropped, with why.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_notes.py::test_in_a_packages_own_notes_only_a_root_label_is_taken_as_the_package
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 67141373a, the carry's base.

## Break

With `root_is_own`, any package label is taken as the shard's package, not only the root's. (Refitted at train 47's (A), 688a5a0a4: the same changed lines, the context lines around them that later carries reworded left out.)

```diff
--- a/voc-datalake/lambda/engineering/knowledge/notes.py
+++ b/voc-datalake/lambda/engineering/knowledge/notes.py
@@ -183,5 +183,5 @@
                 _drop(dropped, 'schema')
             continue
         named = data.get('package', package)
-        if root_is_own and named == ROOT:
+        if root_is_own:
             named = package
```

## Red

```
____ test_in_a_packages_own_notes_only_a_root_label_is_taken_as_the_package ____
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_notes.py:104: in test_in_a_packages_own_notes_only_a_root_label_is_taken_as_the_package
    assert [(n.package, n.claim) for n in batch.notes] == [('packages/web', json.loads(line())['claim']),
E   AssertionError: assert [('packages/w... a package.')] == [('packages/w...of the API.')]
E     
E     At index 1 diff: ('packages/web', 'Said of the API.') != ('packages/api', 'Said of the API.')
E     Left contains one more item: ('packages/web', 'Not a package.')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_notes.py::test_in_a_packages_own_notes_only_a_root_label_is_taken_as_the_package
============================== 1 failed in 0.36s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_notes.py::test_in_a_packages_own_notes_only_a_root_label_is_taken_as_the_package
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

## Reasons

- **Tests the item.** With `root_is_own`, only a root label becomes the shard's package; another known package stays its own and an unknown one is dropped.
- **Real path.** The real `parse_notes` on note lines built by the test: the parser's own edge.
- **Not a tautology.** The expected packages, keys, claims and log fields are the test's own literals, not values the code computed.
- **Fails on the break.** With the break (with `root_is_own`, any package label is taken as the shard's package, not only the root's.), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.216.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
