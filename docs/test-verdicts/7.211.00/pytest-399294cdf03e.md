---
item: 7.211.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py::test_a_claim_said_again_beside_a_kept_one_on_its_subject_is_applied_not_flagged
digest: 8e669aa738abf4ce7e2f8639bb197805ece6991bc8ba3107993dca7c47f98d3e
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

A refresh never silently replaces a cited claim it contradicts (the owner's 08:40, KB P2). In a document the refresh learns again, a previous machine claim it does not say again, on a subject it says something new on, stays when it is cited and its citations are not known gone; the refreshed claims on that subject are flagged against it (with the version they start from), not applied, and the approver sees both claims with their citations. A subject a person's edit holds is never contested this way; an edit that says or replaces the refreshed claim settles the flag; the agents' read leaves the flag out.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py::test_a_claim_said_again_beside_a_kept_one_on_its_subject_is_applied_not_flagged
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at f4f68aac1, the carry's base.

## Break

A claim the refresh says again beside a kept one on its subject is flagged, not applied (the said-again test in `_document` dropped). (Refitted at train 47's (A), 688a5a0a4: the same changed lines, the context lines around them that later carries reworded left out.)

```diff
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -329,2 +329,2 @@
             claims[note.key] = _with_citations(claims[note.key], note.citations)
-        elif note.subject in edited_subjects and not ((note.key, note.subject) in said_again
+        elif note.subject in edited_subjects and not (False
```

## Red

```
_ test_a_claim_said_again_beside_a_kept_one_on_its_subject_is_applied_not_flagged _
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py:126: in test_a_claim_said_again_beside_a_kept_one_on_its_subject_is_applied_not_flagged
    assert set(refreshed.documents[KIND]) == {ONLY_DIVIDE, also}
E   AssertionError: assert {Note(kind='c...', refused=0)} == {Note(kind='c...', refused=0)}
E     
E     Extra items in the right set:
E     Note(kind='convention', package='packages/web', claim='add() validates nothing.', citations=('packages/web/src/app.ts:30',), subject='input validation', author='', refused=0)
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py::test_a_claim_said_again_beside_a_kept_one_on_its_subject_is_applied_not_flagged
============================== 1 failed in 0.37s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py::test_a_claim_said_again_beside_a_kept_one_on_its_subject_is_applied_not_flagged
============================== 1 passed in 0.34s ===============================
```

```
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.33s ===============================
```

## Reasons

- **Tests the item.** A claim the refresh says again on a contested subject is applied beside the kept one; only the new claim is flagged.
- **Real path.** The real `reduce_package`, `apply_edits`, `render` and the pack's JSON, on fixed notes: the module's own edges.
- **Not a tautology.** The expected claims, flags and texts are literals of the test, not values the code under test computed.
- **Fails on the break.** With said-again claims flagged, the document lacks it and the flags hold two.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/112 on the carry of 7.176.00 as 7.211.00 (tree 696eed69, at 01dde8fe1), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/116 on the carry of voc-mp-b's 4b2f8e1ae as 7.213.02 (tree b9be0b35, at f4f68aac1): three tests added to this file moved its digest, this test's body unchanged; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.211.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
