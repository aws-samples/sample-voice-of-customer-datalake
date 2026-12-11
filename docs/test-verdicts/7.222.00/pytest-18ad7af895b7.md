---
item: 7.222.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_edit_guard.py::test_an_edit_saying_a_rewording_of_a_persons_claim_never_takes_the_persons_claim_out
digest: 13191b505d2248010fc081804477da30f9cfccb2a4737107c1d23397abfa31b2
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

Tests only: an edit never takes a person's claim out through a likely rewording. apply_edits takes out the kept claim a rewording names when an edit says the rewording's wording, but only a machine claim; a pack.json read back can carry a rewording that names a person's edit.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_edit_guard.py::test_an_edit_saying_a_rewording_of_a_persons_claim_never_takes_the_persons_claim_out
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 643277df0, the carry's base.

## Break

apply_edits' supersede takes out any claim a rewording or flag names when an edit says its wording, a person's too (`not f.edit.author` dropped).

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -563,7 +563,7 @@
     # (each kept machine claim an edit superseded -> that edit, which its other flags now contradict instead)
     # (7.218.00: and each kept claim whose likely rewording an edit now says, so the two are never both published)
     superseded = {f.edit.id: said[(f.claim.kind, f.claim.key)] for f in (*pack.flagged, *pack.reworded)
-                  if not f.edit.author and (f.claim.kind, f.claim.key) in said}
+                  if (f.claim.kind, f.claim.key) in said}
     documents = {kind: [c for c in claims if c.id not in superseded] for kind, claims in documents.items()}
     for edit in checked:
         note = edit.note
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_edit_guard.py F [100%]
voc-datalake/lambda/engineering/knowledge/test/test_reduce_edit_guard.py:25: in test_an_edit_saying_a_rewording_of_a_persons_claim_never_takes_the_persons_claim_out
E   AssertionError: assert {Note(kind='a...', refused=0)} == {Note(kind='a...', refused=0)}
E     
E     Extra items in the right set:
E     Note(kind='architecture', package='calculator', claim='All operations are defined in calculator/ops.py and re-exported...age __init__.py, which holds no logic of its own.', citations=(), subject='module layout', author='admin-1', refused=0)
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/knowledge/test/test_reduce_edit_guard.py::test_an_edit_saying_a_rewording_of_a_persons_claim_never_takes_the_persons_claim_out
========================= 1 failed, 1 warning in 0.32s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_edit_guard.py . [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_edit_guard.py . [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_edit_guard.py . [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An edit saying a stored rewording of a person's claim keeps the person's claim beside it.
- **Real path.** The real `to_json`/`from_json` and `apply_edits` on in-memory notes: the pure reduce, its own edge.
- **Not a tautology.** The expected claims are the test's own notes, not values the reduce computed.
- **Fails on the break.** With the break (apply_edits' supersede takes out any claim a rewording or flag names when an edit says its wording, a person's too (`not f.edit.author` dropped)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/129 on voc-lead's carry of voc-mp-b's f3eb6a538 as 7.222.00 (tree 649d2d95, at 643277df0), the first record of this test: the Break, Red and Green above are this run's. It is the guard voc-eval/124 found unpinned in 7.218.00 (all 276 of knowledge/test green with it dropped).
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.222.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
