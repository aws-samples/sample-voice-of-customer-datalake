---
item: 7.231.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py::test_the_b_checks_test_layout_pair_reads_as_differing
digest: ddf5386e8c564c5a27227d6f1715de5fa8e20236faff3528685ce54b58d8cfa9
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

A refreshed claim that differs from a kept claim on its subject, with no cue that it opposes it, is flagged as differing, not as contradicting (the Mac's b- check of 7.223.00): an opposed pair still reads "contradicts"; neither is applied; `pack.json` writes `opposed` only when false, and an older flag and a person's edit's flag read as opposed; with 7.226.00's two open pins (a note's refused count outside its equality, and the stored count read back up to 1000).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py::test_the_b_checks_test_layout_pair_reads_as_differing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 6e1a0216b, the carry's base.

## Break

A differing pair's line says 'contradicts' under the differs heading.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -695,7 +695,7 @@
             lines += _contradictions([f for f in pairs if f.opposed], numbers)
         if not all(f.opposed for f in pairs):
             lines += ['', differs_heading(version), '']
-            lines += _contradictions([f for f in pairs if not f.opposed], numbers, word='differs from')
+            lines += _contradictions([f for f in pairs if not f.opposed], numbers)
     said_again = [f for f in pack.reworded if f.claim.kind == kind] if review else []
     if said_again:
         lines += ['', REWORDED, '', REWORDED_HELP, '', *_rewordings(said_again, numbers)]
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py:38: in test_the_b_checks_test_layout_pair_reads_as_differing
E   assert 'contradicts' not in '# Architect..._ops.py:1`\n'
E     
E     'contradicts' is contained here:
E       res.[^2] (contradicts: "All tests live in one flat file, tests/test\_ops.py, named after the operations module it covers."[^1])
E     ?           +++++++++++
E       
E       [^1]: `tests/test_ops.py:3`
E       [^2]: `tests/test_ops.py:1`
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py::test_the_b_checks_test_layout_pair_reads_as_differing
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py . [100%]
========================= 1 passed, 1 warning in 0.18s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py . [100%]
========================= 1 passed, 1 warning in 0.18s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py . [100%]
========================= 1 passed, 1 warning in 0.18s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The b checks test layout pair reads as differing.
- **Real path.** The real `reduce_package`, `apply_edits`, `render`, `to_json` and `from_json` over real `Note`s, with the fixture's citation rules; nothing of the reduce mocked.
- **Not a tautology.** The expected headings, claims and flags are the test's literals over its own notes, not values computed.
- **Fails on the break.** With the break (a differing pair's line says 'contradicts' under the differs heading), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/139 on voc-lead's carry of voc-mp-b's 063c331a9 as 7.231.00 (tree 838dd3a1, at 6e1a0216b), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/196 on voc-lead's carry of voc-mp-b's beedc08dc as 7.277.00 (tree dc2b962b, at b36240827): its file changed (the differs heading's literal follows the reducer's new wording), which moved its digest. The Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.231.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
