---
item: 7.211.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py::test_a_refresh_only_repeating_a_claim_contests_nothing_and_the_other_is_dropped_as_before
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py::test_a_refresh_only_repeating_a_claim_contests_nothing_and_the_other_is_dropped_as_before
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at f4f68aac1, the carry's base.

## Break

A subject counts as contested even when the refresh only repeats a claim it made there.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -414,7 +414,7 @@
     (``check``, asked only for these). A claim the refresh says again is merged as before."""
     # (contested: a subject the refresh says something new on, not only what the previous document said there)
     before = _pairs(previous.documents.get(kind, ()))
-    subjects = ({n.subject for n in mapped if n.subject and (n.key, n.subject) not in before}
+    subjects = ({n.subject for n in mapped if n.subject}
                 - {e.subject for e in edits if e.subject})
     said = {n.key for n in mapped}
     return [n for n in previous.documents.get(kind, ())
```

## Red

```
_ test_a_refresh_only_repeating_a_claim_contests_nothing_and_the_other_is_dropped_as_before _
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py:142: in test_a_refresh_only_repeating_a_claim_contests_nothing_and_the_other_is_dropped_as_before
    assert refreshed.documents[KIND] == (also,)
E   AssertionError: assert (Note(kind='c...', refused=0)) == (Note(kind='c..., refused=0),)
E     
E     Left contains one more item: Note(kind='convention', package='packages/web', claim='Only divide() validates its input.', citations=('packages/web/src/app.ts:12',), subject='input validation', author='', refused=0)
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py::test_a_refresh_only_repeating_a_claim_contests_nothing_and_the_other_is_dropped_as_before
============================== 1 failed in 0.37s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py::test_a_refresh_only_repeating_a_claim_contests_nothing_and_the_other_is_dropped_as_before
============================== 1 passed in 0.36s ===============================
```

```
============================== 1 passed in 0.35s ===============================
```

```
============================== 1 passed in 0.34s ===============================
```

## Reasons

- **Tests the item.** A refresh that only repeats a claim contests nothing: the other claim is dropped as before.
- **Real path.** The real `reduce_package`, `apply_edits`, `render` and the pack's JSON, on fixed notes: the module's own edges.
- **Not a tautology.** The expected claims, flags and texts are literals of the test, not values the code under test computed.
- **Fails on the break.** With the subject contested, the other claim is kept and the repeated one flagged.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/112 on the carry of 7.176.00 as 7.211.00 (tree 696eed69, at 01dde8fe1), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/116 on the carry of voc-mp-b's 4b2f8e1ae as 7.213.02 (tree b9be0b35, at f4f68aac1): three tests added to this file moved its digest, this test's body unchanged; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.211.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
