---
item: 7.232.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py::test_an_opposing_claim_under_a_new_subject_never_pairs
digest: a331fcf77de7cfa51d7fb1299a34d721022c90e2c395eff4345de0da7bcca88b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py::test_an_opposing_claim_under_a_new_subject_never_pairs
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at fb6f7383e, the carry's base.

## Break

An opposing claim may pair (opposes not asked).

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -490,8 +490,7 @@
     left: list[Note] = []
     for kept in gone:
         match = next((n for n in claims if n.key in refreshed and n.key not in taken
-                      and n.subject != kept.subject and _shares_line(n, kept) and same_fact(n.claim, kept.claim)
-                      and not opposes(n.claim, kept.claim)), None)
+                      and n.subject != kept.subject and _shares_line(n, kept) and same_fact(n.claim, kept.claim)), None)
         # (asked last, and only for a claim that would pair: a shared line already means the kept claim has a
         # citation. After the kept documents' and the refreshed claims' own questions, so under the check's read
         # bounds the answer may be "not known", which pairs, as a kept claim not known gone stays elsewhere)
```

## Red

```
____________ test_an_opposing_claim_under_a_new_subject_never_pairs ____________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py:136: in test_an_opposing_claim_under_a_new_subject_never_pairs
    assert pack.reworded == ()
E   AssertionError: assert (Flagged(clai...pposed=True),) == ()
E     
E     Left contains one more item: Flagged(claim=Note(kind='convention', package='calculator', claim='divide() does not raise ZeroDivisionError when b is...calculator/ops.py:18', 'calculator/ops.py:19'), subject='divide by zero', author='', refused=0), since=8, opposed=True)
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py::test_an_opposing_claim_under_a_new_subject_never_pairs
============================== 1 failed in 0.62s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_renamed_subjects.py::test_an_opposing_claim_under_a_new_subject_never_pairs
============================== 1 passed in 0.59s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

## Reasons

- **Tests the item.** An opposing claim under a new subject never pairs.
- **Real path.** The real `reduce_package` and `render` over real `Note`s; for the drop log, the run's end (`_draft`) over the moto world of the understand-end suite, with the real pack store (one test wraps it so its claim fails); nothing of the reduce or the log mocked.
- **Not a tautology.** The expected pairs, drops, documents and logged subjects are the test's literals over its own notes, not values computed.
- **Fails on the break.** With the break (an opposing claim may pair (opposes not asked)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/140 on voc-lead's carry of voc-mp-b's 14a4a3d00 as 7.232.00 (tree 84a13f6a, at fb6f7383e), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.232.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
