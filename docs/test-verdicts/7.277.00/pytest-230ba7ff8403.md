---
item: 7.277.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py::test_no_flag_tells_the_approver_to_edit_a_claim
digest: a8d748d34e397fd8e6d455a4999e262f5c1feaa9d58ee1fa2b976c5c1cd3695d
verdict: ACCEPT
evaluator: voc-eval2/1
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
_______________ test_no_flag_tells_the_approver_to_edit_a_claim ________________
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py:50: in test_no_flag_tells_the_approver_to_edit_a_claim
    assert not _told_to_edit(_review_text())
E   assert not True
E    +  where True = _told_to_edit('# Architecture: `tests`\n\n- **test layout**: All tests live in one flat file, tests/test\\_ops.py, named after the o... this example."[^1][^2])\n\n[^1]: `calculator/ops.py:24`\n[^2]: `calculator/ops.py:25`\n[^3]: `calculator/ops.py:23`\n')
E    +    where '# Architecture: `tests`\n\n- **test layout**: All tests live in one flat file, tests/test\\_ops.py, named after the o... this example."[^1][^2])\n\n[^1]: `calculator/ops.py:24`\n[^2]: `calculator/ops.py:25`\n[^3]: `calculator/ops.py:23`\n' = _review_text()
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py::test_no_flag_tells_the_approver_to_edit_a_claim
============================== 1 failed in 0.36s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py::test_no_flag_tells_the_approver_to_edit_a_claim
============================== 1 passed in 0.34s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

## Reasons

- **Tests the item.** No flag tells the approver to edit a claim.
- **Real path.** The real reducer's guidance (`knowledge/reduce.py` differs_heading and REWORDED_HELP, through the draft it renders) and the dev mock's file it is held to; nothing of the rule under test mocked.
- **Not a tautology.** The expected wording is the test's literals, not text the code under test computed.
- **Fails on the break.** With the break (the differs heading tells the approver to edit the kept claim again), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/196 on voc-lead's carry of voc-mp-b's beedc08dc as 7.277.00 (tree dc2b962b, at b36240827), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.277.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
