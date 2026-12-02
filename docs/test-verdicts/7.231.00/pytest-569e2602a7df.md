---
item: 7.231.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py::test_neither_is_applied_and_the_kept_claim_stands
digest: d19992ee5b6443ed407d7ce4a3b637611317e50f25fc0c4e7ea81703a84548cb
verdict: ACCEPT
evaluator: voc-eval/139
author: voc-mp-b/author
sha: 6e1a0216b
tree: 838dd3a114dd6c92773856a2d5dde51057242d44
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A refreshed claim that differs from a kept claim on its subject, with no cue that it opposes it, is flagged as differing, not as contradicting (the Mac's b- check of 7.223.00): an opposed pair still reads "contradicts"; neither is applied; `pack.json` writes `opposed` only when false, and an older flag and a person's edit's flag read as opposed; with 7.226.00's two open pins (a note's refused count outside its equality, and the stored count read back up to 1000).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py::test_neither_is_applied_and_the_kept_claim_stands
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 6e1a0216b, the carry's base.

## Break

A flagged pair's refreshed claim is put in the document beside the kept one (applied).

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -377,7 +377,7 @@
         said_again = _pairs(previous.documents.get(kind, ())) if held and previous is not None else frozenset()
         claims, contradicted = _document(mapped, [*held, *own_edits], said_again=said_again,
                                          held_subjects={n.subject for n in held})
-        documents[kind] = tuple(claims)
+        documents[kind] = tuple([*claims, *(f.claim for f in contradicted)])
         flagged.extend(_against_each(contradicted, held, base.version if base is not None else 0))
         if previous is not None and base is not None:
             # (a claim found again but flagged, against an edit made since, was found: it is listed as flagged only)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py:52: in test_neither_is_applied_and_the_kept_claim_stands
E   AssertionError: assert ['All tests l...or fixtures.'] == ['All tests l...e it covers.']
E     
E     Left contains one more item: 'Tests are plain pytest functions named test_<operation> in one module, test_ops.py, with bare assert statements and no classes or fixtures.'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py::test_neither_is_applied_and_the_kept_claim_stands
========================= 1 failed, 1 warning in 0.17s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py . [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py . [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py . [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Neither is applied and the kept claim stands.
- **Real path.** The real `reduce_package`, `apply_edits`, `render`, `to_json` and `from_json` over real `Note`s, with the fixture's citation rules; nothing of the reduce mocked.
- **Not a tautology.** The expected headings, claims and flags are the test's literals over its own notes, not values computed.
- **Fails on the break.** With the break (a flagged pair's refreshed claim is put in the document beside the kept one (applied)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/139 on voc-lead's carry of voc-mp-b's 063c331a9 as 7.231.00 (tree 838dd3a1, at 6e1a0216b), the first record of this test: the Break, Red and Green above are this run's.
