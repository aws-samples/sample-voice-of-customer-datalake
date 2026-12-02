---
item: 7.232.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py::test_the_approver_reads_each_renamed_claim_beside_the_kept_one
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py::test_the_approver_reads_each_renamed_claim_beside_the_kept_one
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at fb6f7383e, the carry's base.

## Break

A paired kept claim is still listed as dropped.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -390,7 +390,7 @@
             # (only a claim new to this refresh may say a kept claim again: one the previous document holds, word for
             # word, was found again and stays; round 1)
             new = {n.key for n in mapped} - {n.key for n in previous.documents.get(kind, ())}
-            claims, renamed, gone = _renamed(gone, claims, new, check, base.version)
+            claims, renamed, _ = _renamed(gone, claims, new, check, base.version)
             reworded.extend(renamed)
             dropped.extend(gone)
         documents[kind] = tuple(claims)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py:74: in test_the_approver_reads_each_renamed_claim_beside_the_kept_one
E   AssertionError: assert 'Dropped since version 8' not in '# Conventio...ops.py:25`\n'
E     
E     'Dropped since version 8' is contained here:
E       [^7])
E       
E       ## Dropped since version 8: not found again by this refresh
E     ?    +++++++++++++++++++++++
E       ...
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py::test_the_approver_reads_each_renamed_claim_beside_the_kept_one
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The approver reads each renamed claim beside the kept one.
- **Real path.** The real `reduce_package` and `render` over real `Note`s; for the drop log, the run's end (`_draft`) over the moto world of the understand-end suite, with the real pack store (one test wraps it so its claim fails); nothing of the reduce or the log mocked.
- **Not a tautology.** The expected pairs, drops, documents and logged subjects are the test's literals over its own notes, not values computed.
- **Fails on the break.** With the break (a paired kept claim is still listed as dropped), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/140 on voc-lead's carry of voc-mp-b's 14a4a3d00 as 7.232.00 (tree 84a13f6a, at fb6f7383e), the first record of this test: the Break, Red and Green above are this run's.
