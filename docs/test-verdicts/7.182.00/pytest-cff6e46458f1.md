---
item: 7.182.00
test: voc-datalake/lambda/shared/test/test_person_names.py::test_a_name_is_kept_for_the_ttl_then_read_again
digest: 2fbe1e7366b2bfc23c4c64837af704170384dec86bea98fe59f59c8818d59bed
verdict: ACCEPT
evaluator: voc-eval/88
author: voc-mp-b/author
sha: b8936e74e
tree: 3b498d625de0966832d287b5994e771823a060f4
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
collected 1 item
voc-datalake/lambda/shared/test/test_person_names.py F                   [100%]
voc-datalake/lambda/shared/test/test_person_names.py:75: in test_a_name_is_kept_for_the_ttl_then_read_again
E   AssertionError: assert {'11111111-11...'Ada Example'} == {}
E     
E     Left contains 1 more item:
E     {'11111111-1111-4111-8111-111111111111': 'Ada Example'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_person_names.py::test_a_name_is_kept_for_the_ttl_then_read_again
========================= 1 failed, 1 warning in 0.32s =========================
```

## Green

After `person_names.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_person_names.py .                   [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_person_names.py .                   [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_person_names.py .                   [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A name read is kept for TTL_SECONDS and read again after.
- **Real path.** The module's real `PersonNames` with an injected clock and look-up (the user pool's edge).
- **Not a tautology.** The names, counts and times are literals of the test; the clock is the test's own.
- **Fails on the break.** With the TTL check dropped, the name is not read again (line 75).
- **Stable.** Green 3/3 after the restore; an injected clock, no sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Recorded** by voc-eval/88 at voc-lead's carry of 7.158.00 as 7.182.00 (tree 3b498d62, at b8936e74e): the gate now takes a break in a staged file (7.162.01), so this draft (refused at c0f32e83c, where person_names.py did not exist) is recorded; the Break, Red and Green above are this run's.
