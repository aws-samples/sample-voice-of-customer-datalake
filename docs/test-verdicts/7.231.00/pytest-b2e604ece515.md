---
item: 7.231.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py::test_a_differing_flag_is_kept_in_pack_json_and_an_older_flag_reads_as_contradicting
digest: b2b88a77b2b1a13495b8d99742be8d8918a594b7744381414182a29d2f300689
verdict: ACCEPT
evaluator: voc-eval/196
author: voc-mp-b/author
sha: b36240827
tree: dc2b962b389189bf2274e2e880c05d000d70f5fc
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py::test_a_differing_flag_is_kept_in_pack_json_and_an_older_flag_reads_as_contradicting
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 6e1a0216b, the carry's base.

## Break

A flag with no `opposed` (an older one) reads as differing.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -806,7 +806,7 @@
         claim, edit = _note(package, str(raw['kind']), raw.get('claim')), edits.get(str(raw.get('edit')))
         if claim is not None and edit is not None:
             pairs.append(Flagged(claim, edit, 0 if edit.author else _version(raw.get('since')),
-                                 bool(edit.author) or raw.get('opposed') is not False))
+                                 bool(edit.author) or raw.get('opposed') is True))
     return tuple(pairs)
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py:64: in test_a_differing_flag_is_kept_in_pack_json_and_an_older_flag_reads_as_contradicting
E   assert [False] == [True]
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py::test_a_differing_flag_is_kept_in_pack_json_and_an_older_flag_reads_as_contradicting
========================= 1 failed, 1 warning in 0.20s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A differing flag is kept in pack json and an older flag reads as contradicting.
- **Real path.** The real `reduce_package`, `apply_edits`, `render`, `to_json` and `from_json` over real `Note`s, with the fixture's citation rules; nothing of the reduce mocked.
- **Not a tautology.** The expected headings, claims and flags are the test's literals over its own notes, not values computed.
- **Fails on the break.** With the break (a flag with no `opposed` (an older one) reads as differing), the test fails at its own assertion. (The break that makes pack.json always write `opposed` turns this test red too, at its `'opposed' not in` assertion.)
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/139 on voc-lead's carry of voc-mp-b's 063c331a9 as 7.231.00 (tree 838dd3a1, at 6e1a0216b), the first record of this test: the Break, Red and Green above are this run's.
- **Judged** by voc-eval/139 on voc-lead's carry of voc-mp-b's 063c331a9 as 7.231.00 (tree 838dd3a1, at 6e1a0216b), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/196 on voc-lead's carry of voc-mp-b's beedc08dc as 7.277.00 (tree dc2b962b, at b36240827): its file changed (the differs heading's literal follows the reducer's new wording), which moved its digest. The Break, Red and Green above are this run's.
