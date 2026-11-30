---
item: 7.186.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py::test_a_flag_of_a_document_learned_again_without_its_contradiction_is_gone
digest: f7b9549547a8c2bb0385860a3493fcddf27765ade694d629de262725c9269634
verdict: ACCEPT
evaluator: voc-eval/93
author: voc-mp-b/author
sha: 642f9b29c
tree: fc08780667d9b28282589d293a0ae3b97d03adfe
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A knowledge-base refresh keeps the previous version's documents its notes do not cover: a document no note of the package touches is v1's as it was (its claims, their citations, its flags), on both drafting paths through `publish_refresh`; a document the refresh learned something for is built wholly from its notes (people's edits aside), so a document it learned nothing for is never blanked.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py::test_a_flag_of_a_document_learned_again_without_its_contradiction_is_gone
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's commit (a9b90b3dd, tree above; the next release's unstaged edits left out), on Python 3.15.2, one test file at a time. The author's tree was not edited. Recorded at c0f32e83c, where this release's base records are.

## Break

Every document is the previous version's, learned again or not (the `kind not in learned` test dropped).

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -108,7 +108,7 @@
     documents: dict[str, tuple[Note, ...]] = {}
     flagged: list[Flagged] = []
     for kind in KINDS:
-        if previous is not None and kind not in learned:
+        if previous is not None:
             documents[kind] = tuple(previous.documents.get(kind, ()))
             flagged.extend(f for f in previous.flagged if f.claim.kind == kind)
             continue
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py F    [100%]
voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py:67: in test_a_flag_of_a_document_learned_again_without_its_contradiction_is_gone
E   AssertionError: assert () != ()
E    +  where () = Pack(package='packages/web', documents={'architecture': (Note(kind='architecture', package='packages/web', claim='Rout...ations=(), subject='tests', author='admin-1'),), 'ci': (), 'glossary': (), 'how-we-work': ()}, flagged=(), packages=()).flagged
FAILED voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py::test_a_flag_of_a_document_learned_again_without_its_contradiction_is_gone
========================= 1 failed, 1 warning in 0.26s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py .    [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py .    [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py .    [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A flag of a document learned again, without its contradiction any more, is gone.
- **Real path.** The real `reduce_package` over the test's literal notes and a real previous pack; nothing mocked.
- **Not a tautology.** The expected notes, claims and flags are literals of the test, not values the code under test computed.
- **Fails on the break.** With every document kept, v1's flag stays (line 67).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Recorded** by voc-eval/93 at voc-lead's carry of 7.173.00 as 7.186.00 (tree fc087806, at 642f9b29c): the same break; the Break, Red and Green above are this run's.
