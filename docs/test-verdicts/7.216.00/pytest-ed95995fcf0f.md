---
item: 7.216.00
test: voc-datalake/lambda/engineering/knowledge/test/test_notes.py::test_in_a_packages_own_notes_only_a_root_label_is_taken_as_the_package
digest: a9844c011a66c41d8a8cc281eb4d19f087b41bf9e96c7c73f5ab2af346c616b1
verdict: ACCEPT
evaluator: voc-eval/121
author: voc-mp-b/author
sha: 67141373a
tree: e02d94eddff464e512deaa74b05228e84aa02d39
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

With `root_is_own`, any package label is taken as the shard's package, not only the root's.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/notes.py b/voc-datalake/lambda/engineering/knowledge/notes.py
--- a/voc-datalake/lambda/engineering/knowledge/notes.py
+++ b/voc-datalake/lambda/engineering/knowledge/notes.py
@@ -170,7 +170,7 @@
                 _drop(dropped, 'schema')
             continue
         named = data.get('package', package)
-        if root_is_own and named == ROOT:
+        if root_is_own:
             named = package
         if not isinstance(named, str) or named not in packages:
             _drop(dropped, 'package')
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_notes.py F           [100%]
voc-datalake/lambda/engineering/knowledge/test/test_notes.py:104: in test_in_a_packages_own_notes_only_a_root_label_is_taken_as_the_package
E   AssertionError: assert [('packages/w... a package.')] == [('packages/w...of the API.')]
E     
E     At index 1 diff: ('packages/web', 'Said of the API.') != ('packages/api', 'Said of the API.')
E     Left contains one more item: ('packages/web', 'Not a package.')
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/knowledge/test/test_notes.py::test_in_a_packages_own_notes_only_a_root_label_is_taken_as_the_package
========================= 1 failed, 1 warning in 0.32s =========================
```

## Green

After `notes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_notes.py .           [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_notes.py .           [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_notes.py .           [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** With `root_is_own`, only a root label becomes the shard's package; another known package stays its own and an unknown one is dropped.
- **Real path.** The real `parse_notes` on note lines built by the test: the parser's own edge.
- **Not a tautology.** The expected packages, keys, claims and log fields are the test's own literals, not values the code computed.
- **Fails on the break.** With the break (with `root_is_own`, any package label is taken as the shard's package, not only the root's.), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a), the first record of this test: the Break, Red and Green above are this run's.
