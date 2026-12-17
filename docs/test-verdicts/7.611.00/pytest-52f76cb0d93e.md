---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_feedback_forms_archive_is_labelled_by_its_feedback_id_as_the_writers_build_it
digest: 0e44dfe06e5aee461ea998a8e34ae224f3cd530c5dbfefcbfc1ea45104669c06
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ab314f6812627aaad5376a2c10408a43b9527db3
tree: 7f93c54a69506de54aa49d11650de9d2bd8c578e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's item 1 (12-15: "go with your recommendations"), release (i): the erasure path deletes default's copy of a source erased after M2, each delete logged with its tombstone, never by th…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_feedback_forms_archive_is_labelled_by_its_feedback_id_as_the_writers_build_it
```



## Break

A feedback form's archive stem is derived as a message id, not read as the feedback_id.

```diff
diff --git a/voc-datalake/lambda/shared/gone_labels.py b/voc-datalake/lambda/shared/gone_labels.py
--- a/voc-datalake/lambda/shared/gone_labels.py
+++ b/voc-datalake/lambda/shared/gone_labels.py
@@ -83,5 +83,5 @@
         platform = parts[1]
         if archive is None or not _PLAIN.match(archive.stem) or not _PLAIN.match(platform):
             return None
-        return platform, (archive.stem if platform in STEM_IS_FEEDBACK_ID else feedback_item_id(platform, archive.stem))
+        return platform, feedback_item_id(platform, archive.stem)  # voc-eval break
     return None
```

## Red

```
_ test_a_feedback_forms_archive_is_labelled_by_its_feedback_id_as_the_writers_build_it _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:563: in test_a_feedback_forms_archive_is_labelled_by_its_feedback_id_as_the_writers_build_it
    assert gone_labels.label_of('raw', version_key(folder, SHA)) == (FEEDBACK_FORM_SOURCE, feedback_id)
E   AssertionError: assert ('feedback_fo...fcd7e6eb8b37') == ('feedback_fo...70867728950e')
E     
E     At index 1 diff: '25712523b65a3b6f928efcd7e6eb8b37' != '0f8fad5b-d9cb-469f-a165-70867728950e'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_feedback_forms_archive_is_labelled_by_its_feedback_id_as_the_writers_build_it
============================== 1 failed in 0.61s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_feedback_forms_archive_is_labelled_by_its_feedback_id_as_the_writers_build_it
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.51s ===============================
```

## Reasons

- **Tests the item.** A feedback forms archive is labelled by its feedback id as the writers build it.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a feedback form's archive stem is derived as a message id, not read as the feedback_id), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
