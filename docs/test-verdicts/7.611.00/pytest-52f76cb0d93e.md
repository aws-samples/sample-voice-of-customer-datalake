---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_feedback_forms_archive_is_labelled_by_its_feedback_id_as_the_writers_build_it
digest: ed8e35c1a3af3ecfb349a23bc359bfc6248554d618edf126827ede30b2c6fc38
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 62c11ac01
tree: 83bed968ea838089459e451380ac9843e47a8f70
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
@@ -83,7 +83,7 @@
         platform = parts[1]
         if archive is None or not _PLAIN.match(archive.stem) or not _PLAIN.match(platform):
             return None
-        return platform, (archive.stem if platform in STEM_IS_FEEDBACK_ID else feedback_item_id(platform, archive.stem))
+        return platform, feedback_item_id(platform, archive.stem)  # voc-eval break
     return None
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:561: in test_a_feedback_forms_archive_is_labelled_by_its_feedback_id_as_the_writers_build_it
E   AssertionError: assert ('feedback_fo...fcd7e6eb8b37') == ('feedback_fo...70867728950e')
E     
E     At index 1 diff: '25712523b65a3b6f928efcd7e6eb8b37' != '0f8fad5b-d9cb-469f-a165-70867728950e'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_feedback_forms_archive_is_labelled_by_its_feedback_id_as_the_writers_build_it
========================= 1 failed, 1 warning in 0.15s =========================
```

## Green

After `gone_labels.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

## Reasons

- **Tests the item.** A feedback forms archive is labelled by its feedback id as the writers build it.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a feedback form's archive stem is derived as a message id, not read as the feedback_id), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
