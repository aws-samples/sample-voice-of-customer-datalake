---
item: 7.186.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py::test_a_refresh_whose_notes_cover_some_documents_keeps_v1s_others_with_their_citations
digest: 9844db5505136faf8a249cc376d3ca32c5ac496b917774a614ffdea561798438
verdict: ACCEPT
evaluator: voc-eval/248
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

A knowledge-base refresh keeps the previous version's documents its notes do not cover: a document no note of the package touches is v1's as it was (its claims, their citations, its flags), on both drafting paths through `publish_refresh`; a document the refresh learned something for is built wholly from its notes (people's edits aside), so a document it learned nothing for is never blanked.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py::test_a_refresh_whose_notes_cover_some_documents_keeps_v1s_others_with_their_citations
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's commit (a9b90b3dd, tree above; the next release's unstaged edits left out), on Python 3.15.2, one test file at a time. The author's tree was not edited. Recorded at c0f32e83c, where this release's base records are.

## Break

`reduce_package` drops the previous version's documents (the keep branch never taken).

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -366,7 +366,7 @@
                                   [e for e in edits if e.kind == kind])
                  for kind in KINDS if kind in learned} if previous is not None else {}
     for kind in KINDS:
-        if previous is not None and kind not in learned:
+        if False:
             documents[kind] = tuple(previous.documents.get(kind, ()))
             flagged.extend(f for f in previous.flagged if f.claim.kind == kind)
             reworded.extend(f for f in previous.reworded if f.claim.kind == kind)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py F    [100%]
voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py:34: in test_a_refresh_whose_notes_cover_some_documents_keeps_v1s_others_with_their_citations
E   AssertionError: assert () == (Note(kind='t..., refused=0),)
E     
E     Right contains one more item: Note(kind='test-strategy', package='packages/web', claim='Tests sit beside the code.', citations=('packages/web/test/app.test.ts:1', 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'), subject='tests', author='', refused=0)
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py::test_a_refresh_whose_notes_cover_some_documents_keeps_v1s_others_with_their_citations
========================= 1 failed, 1 warning in 0.31s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py .    [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py .    [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py .    [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A refresh whose notes cover some documents keeps v1's others, with their citations.
- **Real path.** The real `reduce_package` over the test's literal notes and a real previous pack; nothing mocked.
- **Not a tautology.** The expected notes, claims and flags are literals of the test, not values the code under test computed.
- **Fails on the break.** With the documents dropped, the untouched one is empty (line 34).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Recorded** by voc-eval/93 at voc-lead's carry of 7.173.00 as 7.186.00 (tree fc087806, at 642f9b29c): the same break; the Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.186.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
