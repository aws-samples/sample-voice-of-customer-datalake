---
item: 7.210.00
test: voc-datalake/lambda/engineering/knowledge/test/test_marks_check_edges.py::test_a_kept_citation_the_check_does_not_know_is_not_marked
digest: 93663949dd84d0eeb736bd4b5325f91e18b13c0c057dc485e3cb5f4838aeb067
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_marks_check_edges.py::test_a_kept_citation_the_check_does_not_know_is_not_marked
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c86d8cde6, the carry's base.

## Break

A kept citation the check does not know (None) is marked stale too (`check(c) is False` loosened to `not check(c)`).

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -152,7 +152,7 @@
     stale: tuple[str, ...] = ()
     if check is not None and kept:
         cited = dict.fromkeys(c for kind in KINDS if kind in kept for n in documents[kind] for c in n.citations)
-        stale = tuple(c for c in cited if check(c) is False)
+        stale = tuple(c for c in cited if not check(c))
     return Pack(package, documents, tuple(flagged), tuple(packages) if package == ROOT else (), kept=kept,
                 dropped=tuple(dropped), dropped_since=base.version if dropped and base is not None else 0,
                 stale=stale)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_marks_check_edges.py F [100%]
voc-datalake/lambda/engineering/knowledge/test/test_marks_check_edges.py:41: in test_a_kept_citation_the_check_does_not_know_is_not_marked
E   AssertionError: assert ('aaaaaaaaaaa...aaaaaaaaaaa',) == ()
E     
E     Left contains one more item: 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/knowledge/test/test_marks_check_edges.py::test_a_kept_citation_the_check_does_not_know_is_not_marked
========================= 1 failed, 1 warning in 0.30s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_marks_check_edges.py . [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_marks_check_edges.py . [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_marks_check_edges.py . [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A kept citation the check does not know is not marked stale.
- **Real path.** The real `reduce_package` over literal notes.
- **Not a tautology.** The expected answers and counts are literals of the test.
- **Fails on the break.** With unknown citations marked, `stale` is not empty (line 41).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (tree 881b4473, at c86d8cde6): the same behaviour break; the Break, Red and Green above are this run's.
