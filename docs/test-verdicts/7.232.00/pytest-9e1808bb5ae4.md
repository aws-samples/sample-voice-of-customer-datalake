---
item: 7.232.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py::test_a_renamed_subject_saying_something_else_is_dropped_plus_new
digest: a331fcf77de7cfa51d7fb1299a34d721022c90e2c395eff4345de0da7bcca88b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-b/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py::test_a_renamed_subject_saying_something_else_is_dropped_plus_new
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at fb6f7383e, the carry's base.

## Break

A pair needs no same fact: a shared cited line is enough.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -490,7 +490,7 @@
     left: list[Note] = []
     for kept in gone:
         match = next((n for n in claims if n.key in refreshed and n.key not in taken
-                      and n.subject != kept.subject and _shares_line(n, kept) and same_fact(n.claim, kept.claim)
+                      and n.subject != kept.subject and _shares_line(n, kept)
                       and not opposes(n.claim, kept.claim)), None)
         # (asked last, and only for a claim that would pair: a shared line already means the kept claim has a
         # citation. After the kept documents' and the refreshed claims' own questions, so under the check's read
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py:81: in test_a_renamed_subject_saying_something_else_is_dropped_plus_new
E   AssertionError: assert [] == ['divide by zero']
E     
E     Right contains one more item: 'divide by zero'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py::test_a_renamed_subject_saying_something_else_is_dropped_plus_new
========================= 1 failed, 1 warning in 0.17s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py . [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py . [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py . [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

## Reasons

- **Tests the item.** A renamed subject saying something else is dropped plus new.
- **Real path.** The real `reduce_package` and `render` over real `Note`s; for the drop log, the run's end (`_draft`) over the moto world of the understand-end suite, with the real pack store (one test wraps it so its claim fails); nothing of the reduce or the log mocked.
- **Not a tautology.** The expected pairs, drops, documents and logged subjects are the test's literals over its own notes, not values computed.
- **Fails on the break.** With the break (a pair needs no same fact: a shared cited line is enough), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/140 on voc-lead's carry of voc-mp-b's 14a4a3d00 as 7.232.00 (tree 84a13f6a, at fb6f7383e), the first record of this test: the Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.232.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
