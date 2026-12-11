---
item: 7.210.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_a_persons_edit_is_never_listed_as_dropped
digest: 63fe3eadfd50ebe4349b0e71718277d8f5bdc763c36709f59c2ef6f1a376cd1f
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

A knowledge-base refresh's draft shows what it kept and dropped, for the approver only: a kept document names the version and commit its claims come from (carried through each refresh that keeps it again); a document learned again lists the previous version's machine claims it did not find again, under 'Dropped since version N' (never a person's edit, never a claim found again but flagged); a kept citation the refresh's commit no longer holds (a deleted file, a line past its end, checked against the run's files, within read bounds, the package's own paths only) is marked in its footnote. The marks survive pack.json (malformed ones dropped) and an edit, and none of it is in what agents receive.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_a_persons_edit_is_never_listed_as_dropped
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c86d8cde6, the carry's base.

## Break

The dropped claims are found against the machine claims only, and a person's edit is not left out of them. (Refitted at train 47's (A), 688a5a0a4: The not-found-again claims are now gathered as `gone` (then _renamed, then dropped); found is the machine claims' only and `not n.author` leaves gone, as before.)

```diff
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -389,2 +389,2 @@
-            found = {claim.key for claim in claims} | {f.claim.key for f in contradicted}
-            gone = [n for n in previous.documents.get(kind, ()) if not n.author and n.key not in found]
+            found = {claim.key for claim in claims if not claim.author} | {f.claim.key for f in contradicted}
+            gone = [n for n in previous.documents.get(kind, ()) if n.key not in found]
```

## Red

```
________________ test_a_persons_edit_is_never_listed_as_dropped ________________
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py:84: in test_a_persons_edit_is_never_listed_as_dropped
    assert edit not in refreshed.dropped
E   AssertionError: assert Note(kind='convention', package='packages/web', claim='Logging goes through one logger.', citations=(), subject='logging', author='admin-1', refused=0) not in (Note(kind='convention', package='packages/web', claim='Errors are typed results.', citations=('packages/web/src/app.t...packages/web', claim='Logging goes through one logger.', citations=(), subject='logging', author='admin-1', refused=0))
E    +  where (Note(kind='convention', package='packages/web', claim='Errors are typed results.', citations=('packages/web/src/app.t...packages/web', claim='Logging goes through one logger.', citations=(), subject='logging', author='admin-1', refused=0)) = Pack(package='packages/web', documents={'architecture': (), 'convention': (Note(kind='convention', package='packages/w...h one logger.', citations=(), subject='logging', author='admin-1', refused=0)), dropped_since=1, stale=(), reworded=()).dropped
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_a_persons_edit_is_never_listed_as_dropped
============================== 1 failed in 0.35s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_a_persons_edit_is_never_listed_as_dropped
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

## Reasons

- **Tests the item.** A person's edit is never listed as dropped.
- **Real path.** The real `reduce_package`, `render`, `apply_edits` and pack.json round trip over the test's literal notes; nothing mocked.
- **Not a tautology.** The expected versions, commits, claims, citations and texts are literals of the test, not values the code under test computed.
- **Fails on the break.** With edits counted, the edit is listed (line 84).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.210.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
