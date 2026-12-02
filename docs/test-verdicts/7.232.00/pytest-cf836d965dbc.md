---
item: 7.232.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py::test_the_same_fact_citing_other_lines_is_dropped_plus_new[the-same-lines-of-another-file]
digest: 2dad70826583ce10340a1b05aa8e6afc1022dae254337c2c9dda253e87f24b93
verdict: ACCEPT
evaluator: voc-eval/140
author: voc-mp-b/author
sha: fb6f7383e
tree: 84a13f6a357c2f0f4f1d6b04243c6926386a8f4a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A kept claim said again under a new subject name is listed as said again in other words, not dropped plus new (the Mac's b- check of 7.225.00): a pair needs the same fact (never opposing) and a shared cited line; only a claim new to this refresh pairs, one to one; a kept claim with no citation, or one the refresh's check says is gone, never pairs; and a run's dropped notes are logged once, never again on the Stop's ended path, and still when nothing is drafted or the claim fails.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py::test_the_same_fact_citing_other_lines_is_dropped_plus_new[the-same-lines-of-another-file]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at fb6f7383e, the carry's base.

## Break

A shared line needs no same file: the same lines of any file are shared.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -474,7 +474,7 @@
 def _shares_line(claim: Note, kept: Note) -> bool:
     """``claim`` and ``kept`` cite one same line of one same file (their lines or spans overlap)."""
     theirs = [span for span in map(_cited_lines, kept.citations) if span is not None]
-    return any(path == other and first <= other_last and other_first <= last
+    return any(first <= other_last and other_first <= last
                for path, first, last in filter(None, map(_cited_lines, claim.citations))
                for other, other_first, other_last in theirs)
 
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py:91: in test_the_same_fact_citing_other_lines_is_dropped_plus_new
E   AssertionError: assert [] == ['divide by zero']
E     
E     Right contains one more item: 'divide by zero'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py::test_the_same_fact_citing_other_lines_is_dropped_plus_new[the-same-lines-of-another-file]
========================= 1 failed, 1 warning in 0.18s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py . [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The same fact citing other lines is dropped plus new.
- **Real path.** The real `reduce_package` and `render` over real `Note`s; for the drop log, the run's end (`_draft`) over the moto world of the understand-end suite, with the real pack store (one test wraps it so its claim fails); nothing of the reduce or the log mocked.
- **Not a tautology.** The expected pairs, drops, documents and logged subjects are the test's literals over its own notes, not values computed.
- **Fails on the break.** With the break (a shared line needs no same file: the same lines of any file are shared), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/140 on voc-lead's carry of voc-mp-b's 14a4a3d00 as 7.232.00 (tree 84a13f6a, at fb6f7383e), the first record of this test: the Break, Red and Green above are this run's.
