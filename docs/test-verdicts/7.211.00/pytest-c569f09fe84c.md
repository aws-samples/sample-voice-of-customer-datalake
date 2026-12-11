---
item: 7.211.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py::test_another_refreshed_claim_on_a_superseded_kept_claim_is_then_flagged_against_the_edit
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py::test_another_refreshed_claim_on_a_superseded_kept_claim_is_then_flagged_against_the_edit
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at f4f68aac1, the carry's base.

## Break

The other flags on a superseded kept claim are not moved onto the edit that superseded it.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -573,7 +573,7 @@
         documents[note.kind].append(note)
     agreed = {(e.note.kind, e.note.key) for e in checked}
     replaced = {e.replaces for e in checked}
-    flagged = tuple(Flagged(f.claim, superseded[f.edit.id]) if f.edit.id in superseded else f
+    flagged = tuple(f
                     for f in pack.flagged if (f.claim.kind, f.claim.key) not in agreed and f.edit.id not in replaced)
     # (7.210.00) the marks stay: they say where the version's machine claims came from, which an edit does not change;
     # a dropped claim an edit now says again (or replaces) is no longer listed as dropped
```

## Red

```
_ test_another_refreshed_claim_on_a_superseded_kept_claim_is_then_flagged_against_the_edit _
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py:119: in test_another_refreshed_claim_on_a_superseded_kept_claim_is_then_flagged_against_the_edit
    assert [(f.claim, f.edit) for f in edited.flagged] == [(also, agree)]
E   AssertionError: assert [(Note(kind='..., refused=0))] == [(Note(kind='..., refused=0))]
E     
E     At index 0 diff: (Note(kind='convention', package='packages/web', claim='add() validates nothing.', citations=('b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1',), subject='input validation', author='', refused=0), Note(kind='convention', package='packages/web', claim='Only divide() validates its input.', citations=('packages/web/src/app.ts:12',), subject='input validation', author='', refused=0)) != (Note(kind='convention', package='packages/web', claim='add() validates nothing.', citations=('b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1',), subject='input validation', author='', ...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py::test_another_refreshed_claim_on_a_superseded_kept_claim_is_then_flagged_against_the_edit
============================== 1 failed in 0.38s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py::test_another_refreshed_claim_on_a_superseded_kept_claim_is_then_flagged_against_the_edit
============================== 1 passed in 0.35s ===============================
```

```
============================== 1 passed in 0.35s ===============================
```

```
============================== 1 passed in 0.36s ===============================
```

## Reasons

- **Tests the item.** Once an edit supersedes the kept claim, another refreshed claim flagged against it is flagged against the edit.
- **Real path.** The real `reduce_package`, `apply_edits`, `render` and the pack's JSON, on fixed notes: the module's own edges.
- **Not a tautology.** The expected claims, flags and texts are literals of the test, not values the code under test computed.
- **Fails on the break.** With the flag left on the superseded claim, it does not name the edit.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/112 on the carry of 7.176.00 as 7.211.00 (tree 696eed69, at 01dde8fe1), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/116 on the carry of voc-mp-b's 4b2f8e1ae as 7.213.02 (tree b9be0b35, at f4f68aac1): three tests added to this file moved its digest, this test's body unchanged; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.211.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
