---
item: 7.182.00
test: voc-datalake/lambda/shared/test/test_person_names.py::test_a_name_is_kept_for_the_ttl_then_read_again
digest: 4f5ea8970627527e18ba198ee3ab8ab40faf7a862bfe41507b8fcab97b5e2524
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

KB-1 P3: who approved a knowledge pack or decided a tenets version is named by the user pool's name at read time (shared/person_names.py), never stored, kept a few minutes per container and asked for at most MAX_NAMES people an answer.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_person_names.py::test_a_name_is_kept_for_the_ttl_then_read_again
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's staged tree (b7e871ec, voc-mp-n), on Python 3.15.2, one test at a time. The author's tree was not edited. Recorded at c0f32e83c, as voc-lead asked.

## Break

A kept name never expires (the TTL check dropped).

```diff
diff --git a/voc-datalake/lambda/shared/person_names.py b/voc-datalake/lambda/shared/person_names.py
--- a/voc-datalake/lambda/shared/person_names.py
+++ b/voc-datalake/lambda/shared/person_names.py
@@ -97,7 +97,7 @@
 
     def _fresh(self, sub: str) -> tuple[float, str | None] | None:
         hit = self.cached.get(sub)
-        return hit if hit is not None and self.clock() - hit[0] < self.ttl else None
+        return hit
 
     def _ask(self, sub: str) -> str | None:
         name = self.lookup(sub)
```

## Red

```
_______________ test_a_name_is_kept_for_the_ttl_then_read_again ________________
<scratch>/voc-datalake/lambda/shared/test/test_person_names.py:75: in test_a_name_is_kept_for_the_ttl_then_read_again
    assert names.names([SUB_A]) == {}
E   AssertionError: assert {'11111111-11...'Ada Example'} == {}
E     
E     Left contains 1 more item:
E     {'11111111-1111-4111-8111-111111111111': 'Ada Example'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_person_names.py::test_a_name_is_kept_for_the_ttl_then_read_again
============================== 1 failed in 0.64s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_person_names.py::test_a_name_is_kept_for_the_ttl_then_read_again
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.58s ===============================
```

```
============================== 1 passed in 0.66s ===============================
```

## Reasons

- **Tests the item.** A name read is kept for TTL_SECONDS and read again after.
- **Real path.** The module's real `PersonNames` with an injected clock and look-up (the user pool's edge).
- **Not a tautology.** The names, counts and times are literals of the test; the clock is the test's own.
- **Fails on the break.** With the TTL check dropped, the name is not read again (line 75).
- **Stable.** Green 3/3 after the restore; an injected clock, no sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Recorded** by voc-eval/88 at voc-lead's carry of 7.158.00 as 7.182.00 (tree 3b498d62, at b8936e74e): the gate now takes a break in a staged file (7.162.01), so this draft (refused at c0f32e83c, where person_names.py did not exist) is recorded; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.182.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
