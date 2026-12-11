---
item: 7.186.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py::test_a_refresh_with_no_notes_at_all_is_v1
digest: 9844db5505136faf8a249cc376d3ca32c5ac496b917774a614ffdea561798438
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

A knowledge-base refresh keeps the previous version's documents its notes do not cover: a document no note of the package touches is v1's as it was (its claims, their citations, its flags), on both drafting paths through `publish_refresh`; a document the refresh learned something for is built wholly from its notes (people's edits aside), so a document it learned nothing for is never blanked.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py::test_a_refresh_with_no_notes_at_all_is_v1
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's commit (a9b90b3dd, tree above; the next release's unstaged edits left out), on Python 3.15.2, one test file at a time. The author's tree was not edited. Recorded at c0f32e83c, where this release's base records are.

## Break

`reduce_package` drops the previous version's documents (the keep branch never taken). (Refitted at train 47's (A), 688a5a0a4: the same changed lines, the context lines around them that later carries reworded left out.)

```diff
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -368,2 +368,2 @@
     for kind in KINDS:
-        if previous is not None and kind not in learned:
+        if False:
```

## Red

```
__________________ test_a_refresh_with_no_notes_at_all_is_v1 ___________________
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py:47: in test_a_refresh_with_no_notes_at_all_is_v1
    assert reduce_package(WEB, [], v1).documents == v1.documents
E   AssertionError: assert {'architectur...egy': (), ...} == {'architectur...sed=0),), ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'convention': ()} != {'convention': (Note(kind='convention', package='packages/web', claim='Errors are typed results.', citations=('packages/web/src/app.ts:12',), subject='errors', author='', refused=0),)}
E     {'architecture': ()} != {'architecture': (Note(kind='architecture', package='packages/web', claim='Routes live under src/routes.', citations=('packages/web/src/routes/home.ts:3',), subject='', author='', refused=0),)}
E     {'test-strategy': ()} != {'test-strategy': (Note(kind='test-strategy', package='packages/web',...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py::test_a_refresh_with_no_notes_at_all_is_v1
============================== 1 failed in 0.36s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_carry.py::test_a_refresh_with_no_notes_at_all_is_v1
============================== 1 passed in 0.34s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

## Reasons

- **Tests the item.** A refresh with no notes at all is v1.
- **Real path.** The real `reduce_package` over the test's literal notes and a real previous pack; nothing mocked.
- **Not a tautology.** The expected notes, claims and flags are literals of the test, not values the code under test computed.
- **Fails on the break.** With the documents dropped, the pack is empty (line 47).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Recorded** by voc-eval/93 at voc-lead's carry of 7.173.00 as 7.186.00 (tree fc087806, at 642f9b29c): the same break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.186.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
