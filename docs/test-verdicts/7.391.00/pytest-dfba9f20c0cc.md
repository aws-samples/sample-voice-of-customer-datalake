---
item: 7.391.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_precondition_3s_s12a_reads_the_aspects_names_whatever_their_quotes
digest: e9197b436312d0d066da9356ceacf31a7e1b0c5b3a7a45c239f57e912aa5283b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: f260f3b6c
tree: cca153431ac931ec58d47cdef2107e3df106acd8
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The migration's dry run says truthfully which part of precondition 3's S12a holds: the 01:19 M1 run on b- (7.350.00, 4cc8b5412) refused on s12a, "S12a's code is not in the release (the projects' seam…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_precondition_3s_s12a_reads_the_aspects_names_whatever_their_quotes
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 15's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at de1b9b9d9.

## Break

The aspect's variable name is read only between single quotes.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -322,7 +322,7 @@
 #: What the aspect's file must hold (any quote, a type or ``as const`` tolerated): the variable's name and value, as
 #: shared/project_request_scope.py ``RESOLVE_ENV`` and ``RESOLVE_ON`` read them, and the aspect setting them.
 _ASPECT_NAMES: Final = (
-    r"""PROJECTS_RESOLVE_ENV\b[^=\n]*=\s*(['"`])PROJECTS_RESOLVE\1""",
+    r"""PROJECTS_RESOLVE_ENV\b[^=\n]*=\s*(['])PROJECTS_RESOLVE\1""",
     r"""PROJECTS_RESOLVE_ON\b[^=\n]*=\s*(['"`])true\1""",
     r'addEnvironment\(\s*PROJECTS_RESOLVE_ENV\s*,\s*PROJECTS_RESOLVE_ON\s*[,)]',
 )
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:880: in test_precondition_3s_s12a_reads_the_aspects_names_whatever_their_quotes
E   assert False is True
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_precondition_3s_s12a_reads_the_aspects_names_whatever_their_quotes
========================= 1 failed, 1 warning in 2.23s =========================
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 1.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 1.96s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 1.42s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Precondition 3s s12a reads the aspects names whatever their quotes.
- **Real path.** The real dry run's check (`scripts/workspaces/migrate_default.py` `s12a_check`), loaded by path and run on the checkout's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the aspect's variable name is read only between single quotes), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/244 on voc-lead's train 15 as 7.391.00 (at de1b9b9d9, tree ac79cf73), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.391.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.391.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 19 (at c9289346d) as 7.391.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 24 (at 78db8383a) as 7.391.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.391.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
