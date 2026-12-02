---
item: 7.231.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_refused_pins.py::test_the_same_note_found_again_with_another_count_is_merged_not_doubled
digest: 33754e741ccaa59d807b284706f3dcd5aa0bfdaebfb7cf88ada1c1c9631adcf1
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_refused_pins.py::test_the_same_note_found_again_with_another_count_is_merged_not_doubled
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 6e1a0216b, the carry's base.

## Break

A claim found again keeps the first count, not the larger.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -291,7 +291,7 @@
 
 def _with_citations(note: Note, citations: Iterable[str], refused: int = 0) -> Note:
     return replace(note, citations=tuple(sorted({*note.citations, *citations}))[:MAX_CITATIONS],
-                   refused=max(note.refused, refused))
+                   refused=note.refused)
 
 
 def _merged(notes: Iterable[Note]) -> list[Note]:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_refused_pins.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_refused_pins.py:27: in test_the_same_note_found_again_with_another_count_is_merged_not_doubled
E   AssertionError: assert [('Tests use ...tements.', 1)] == [('Tests use ...tements.', 3)]
E     
E     At index 0 diff: ('Tests use bare assert statements.', 1) != ('Tests use bare assert statements.', 3)
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_refused_pins.py::test_the_same_note_found_again_with_another_count_is_merged_not_doubled
========================= 1 failed, 1 warning in 0.17s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_refused_pins.py . [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_refused_pins.py . [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_refused_pins.py . [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The same note found again with another count is merged not doubled.
- **Real path.** The real `reduce_package`, `apply_edits`, `render`, `to_json` and `from_json` over real `Note`s, with the fixture's citation rules; nothing of the reduce mocked.
- **Not a tautology.** The expected headings, claims and flags are the test's literals over its own notes, not values computed.
- **Fails on the break.** With the break (a claim found again keeps the first count, not the larger), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/139 on voc-lead's carry of voc-mp-b's 063c331a9 as 7.231.00 (tree 838dd3a1, at 6e1a0216b), the first record of this test: the Break, Red and Green above are this run's.
