---
item: 7.210.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_a_learned_again_documents_citations_are_not_checked
digest: daff918012b6bba3a2ff52bb865c01443d4259f2b28255a954b2be7fbdbdebb4
verdict: ACCEPT
evaluator: voc-eval/111
author: voc-mp-b/author
sha: c86d8cde6
tree: 881b447345982b26a0e5c8eb368eef79cfa831fb
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A knowledge-base refresh's draft shows what it kept and dropped, for the approver only: a kept document names the version and commit its claims come from (carried through each refresh that keeps it again); a document learned again lists the previous version's machine claims it did not find again, under 'Dropped since version N' (never a person's edit, never a claim found again but flagged); a kept citation the refresh's commit no longer holds (a deleted file, a line past its end, checked against the run's files, within read bounds, the package's own paths only) is marked in its footnote. The marks survive pack.json (malformed ones dropped) and an edit, and none of it is in what agents receive.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_a_learned_again_documents_citations_are_not_checked
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c86d8cde6, the carry's base.

## Break

The citations of every document are checked, not only the kept ones'.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -151,7 +151,7 @@
             dropped.extend(n for n in previous.documents.get(kind, ()) if not n.author and n.key not in found)
     stale: tuple[str, ...] = ()
     if check is not None and kept:
-        cited = dict.fromkeys(c for kind in KINDS if kind in kept for n in documents[kind] for c in n.citations)
+        cited = dict.fromkeys(c for kind in KINDS for n in documents[kind] for c in n.citations)
         stale = tuple(c for c in cited if check(c) is False)
     return Pack(package, documents, tuple(flagged), tuple(packages) if package == ROOT else (), kept=kept,
                 dropped=tuple(dropped), dropped_since=base.version if dropped and base is not None else 0,
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py F    [100%]
voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py:110: in test_a_learned_again_documents_citations_are_not_checked
E   AssertionError: assert ['packages/we...pp.test.ts:1'] == ['packages/we...pp.test.ts:1']
E     
E     At index 0 diff: 'packages/web/src/app.ts:12' != 'packages/web/test/app.test.ts:1'
E     Left contains 2 more items, first extra item: 'b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_a_learned_again_documents_citations_are_not_checked
========================= 1 failed, 1 warning in 0.33s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py .    [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py .    [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py .    [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A learned-again document's citations are not checked.
- **Real path.** The real `reduce_package`, `render`, `apply_edits` and pack.json round trip over the test's literal notes; nothing mocked.
- **Not a tautology.** The expected versions, commits, claims, citations and texts are literals of the test, not values the code under test computed.
- **Fails on the break.** With every document's checked, its citations are asked (line 110).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (tree 881b4473, at c86d8cde6): the same behaviour break; the Break, Red and Green above are this run's.
