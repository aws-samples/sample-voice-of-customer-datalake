---
item: 7.277.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py::test_no_flag_tells_the_approver_to_edit_a_claim
digest: 73caadacc29d18d5a5fd72d908908b6cc3a74e2b507554d38665172c57c25ba0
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

No flag's guidance in an engineering knowledge draft tells the approver to edit a claim (a draft is approved or rejected, never edited): the "differs" heading says approving applies the rest of the draft and keeps the version's claim as it is, and rejecting applies nothing; the rewordings' line says the kept claim stands when approved and the new wording is not applied; the dev mock shows the same line.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py::test_no_flag_tells_the_approver_to_edit_a_claim
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b36240827, the carry's base.

## Break

The differs heading tells the approver to edit the kept claim again.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -635,8 +635,7 @@
     words: "version 3's claim") on their subject with no opposition cue: the approver decides what they are, with what
     the page offers (the Mac's 20:51 check: a draft is approved or rejected, never edited)."""
     return (f'## Flagged for review: differs from {version} on this subject: check whether it adds to it or replaces '
-            f'it; not applied (approving applies the rest of this draft and keeps {version} as it is; rejecting '
-            'applies nothing from this draft)')
+            'it (edit the kept claim either way); not applied')
 
 
 def _rewordings(pairs: Sequence[Flagged], numbers: dict[str, int]) -> list[str]:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py F [100%]
voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py:50: in test_no_flag_tells_the_approver_to_edit_a_claim
E   assert not True
E    +  where True = _told_to_edit('# Architecture: `tests`\n\n- **test layout**: All tests live in one flat file, tests/test\\_ops.py, named after the o... this example."[^1][^2])\n\n[^1]: `calculator/ops.py:24`\n[^2]: `calculator/ops.py:25`\n[^3]: `calculator/ops.py:23`\n')
E    +    where '# Architecture: `tests`\n\n- **test layout**: All tests live in one flat file, tests/test\\_ops.py, named after the o... this example."[^1][^2])\n\n[^1]: `calculator/ops.py:24`\n[^2]: `calculator/ops.py:25`\n[^3]: `calculator/ops.py:23`\n' = _review_text()
FAILED voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py::test_no_flag_tells_the_approver_to_edit_a_claim
========================= 1 failed, 1 warning in 0.38s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py . [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py . [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py . [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** No flag tells the approver to edit a claim.
- **Real path.** The real reducer's guidance (`knowledge/reduce.py` differs_heading and REWORDED_HELP, through the draft it renders) and the dev mock's file it is held to; nothing of the rule under test mocked.
- **Not a tautology.** The expected wording is the test's literals, not text the code under test computed.
- **Fails on the break.** With the break (the differs heading tells the approver to edit the kept claim again), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/196 on voc-lead's carry of voc-mp-b's beedc08dc as 7.277.00 (tree dc2b962b, at b36240827), the first record of this test: the Break, Red and Green above are this run's.
