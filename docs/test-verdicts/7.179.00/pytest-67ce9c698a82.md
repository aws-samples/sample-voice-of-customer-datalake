---
item: 7.179.00
test: voc-datalake/lambda/jobs/retention/test/test_linked_files_review.py::test_an_erasure_lists_the_items_file_and_each_file_it_was_also_in
digest: 17c10612c093607ec579c12b87d134dab3b20f730c8e09e908a0de4cb088db25
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

An erasure lists the erased item's own whole file and every file it was also in (`also_in_files`) for review.
Before, it listed the item's own file only.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_linked_files_review.py::test_an_erasure_lists_the_items_file_and_each_file_it_was_also_in
```

The command was run on the same scratch tree as this item's other verdicts (ad6e962ef plus 628c909e's 14 staged
lambda files, `cmp`-equal), with `-c`, `--rootdir` and the node id pointing into it (`<scratch>`). Interpreter:
CPython 3.15.2.

## Break

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) `_whole_upload` takes only the item's own file again (the `linked_keys` loop dropped), in the scratch tree:

```diff
diff --git a/voc-datalake/lambda/jobs/retention/copies.py b/voc-datalake/lambda/jobs/retention/copies.py
index e63878b87..9cda2eff7 100644
--- a/voc-datalake/lambda/jobs/retention/copies.py
+++ b/voc-datalake/lambda/jobs/retention/copies.py
@@ -255,7 +255,7 @@ class ItemDeleter:
         # one under the erased source's own folder, which its sweep deletes and so is not listed as kept.
         first = retention.whole_upload_key(item, self._bucket)
         keys: list[str] = [] if first is None else [first]
-        keys += [key for key in raw_file_links.linked_keys(item, self._bucket) if key not in keys]
+        keys += []  # voc-eval3 break: the files it was also in never read
         for key in keys:
             copied = self._copied_from(item, key)
             if copied is None:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______ test_an_erasure_lists_the_items_file_and_each_file_it_was_also_in _______
voc-datalake/lambda/jobs/retention/test/test_linked_files_review.py:28: in test_an_erasure_lists_the_items_file_and_each_file_it_was_also_in
    assert ({first, again} <= raw_keys(aws), _review(aws)) == (True, sorted([first, again]))
E   AssertionError: assert (True, ['raw/...01/up-2.csv']) == (True, ['raw/...01/up-2.csv'])
E     
E     At index 1 diff: ['raw/csv_upload/2026/01/01/up-2.csv'] != ['raw/csv_upload/2026/01/01/up-1.csv', 'raw/csv_upload/2026/01/01/up-2.csv']
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_linked_files_review.py::test_an_erasure_lists_the_items_file_and_each_file_it_was_also_in
============================== 1 failed in 0.50s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_linked_files_review.py .    [100%]

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_linked_files_review.py .    [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_linked_files_review.py .    [100%]

============================== 1 passed in 0.49s ===============================
```

## Reasons

- **tests_item**: after the real erasure, the files are kept, and both the item's own file and the file it was also
  in are on the review list.
- **real_path**: the real erasure job on moto; the AWS store is the only fake.
- **fails_on_break**: without the linked keys, only one file is listed. That is red at its own assertion.
- **not_tautology**: the expected keys are the ones the test wrote.
- **stable_3x**: three green runs, 1 passed each.
- **runs_in_gate**: a module-level `test_` function under the testpaths, with no skip mark.

A gap, noted for the author and not part of this test: the final go's should-fix (a stored link that is not an
upload file of the item's own scope is only listed, never sent through `_one_upload`) has no test that pins it. With
it reverted (`if retention.is_upload_file(item, key) or True:`), `test_linked_files_review.py` and
`test_linked_files_past_the_cap.py` still pass, 5/5.
- **Judged again** by voc-eval/76 on tree ce5f4de5 (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
