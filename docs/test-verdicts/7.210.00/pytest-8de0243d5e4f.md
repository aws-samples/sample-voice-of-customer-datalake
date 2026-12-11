---
item: 7.210.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_the_marks_survive_pack_json_and_an_unmarked_pack_json_is_unchanged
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_the_marks_survive_pack_json_and_an_unmarked_pack_json_is_unchanged
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c86d8cde6, the carry's base.

## Break

pack.json never holds `kept`. (Refitted at train 47's (A), 688a5a0a4: the same changed lines, the context lines around them that later carries reworded left out.)

```diff
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -723,7 +723,5 @@
             'packages': [{'path': p.path, 'name': p.name, 'kinds': list(p.kinds), 'workspace': p.workspace,
                           'owners': list(p.owners)} for p in pack.packages],
             # (7.210.00) what the refresh kept and dropped, only when there is any: an unmarked pack's bytes as before
-            **({'kept': {kind: {'version': o.version, 'built_from': o.built_from} for kind, o in pack.kept.items()}}
-               if pack.kept else {}),
             **({'dropped': [{'kind': n.kind, 'claim': _note_json(n)} for n in pack.dropped],
                 'dropped_since': pack.dropped_since} if pack.dropped else {}),
```

## Red

```
___ test_the_marks_survive_pack_json_and_an_unmarked_pack_json_is_unchanged ____
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py:123: in test_the_marks_survive_pack_json_and_an_unmarked_pack_json_is_unchanged
    assert (again.kept, again.dropped, again.dropped_since, again.stale) == (
E   AssertionError: assert ({}, (Note(ki....test.ts:1',)) == ({'test-strat....test.ts:1',))
E     
E     At index 0 diff: {} != {'test-strategy': Origin(version=1, built_from='aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa')}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_the_marks_survive_pack_json_and_an_unmarked_pack_json_is_unchanged
============================== 1 failed in 0.55s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_the_marks_survive_pack_json_and_an_unmarked_pack_json_is_unchanged
============================== 1 passed in 0.34s ===============================
```

```
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.33s ===============================
```

## Reasons

- **Tests the item.** The marks survive pack.json, and an unmarked pack's JSON is unchanged.
- **Real path.** The real `reduce_package`, `render`, `apply_edits` and pack.json round trip over the test's literal notes; nothing mocked.
- **Not a tautology.** The expected versions, commits, claims, citations and texts are literals of the test, not values the code under test computed.
- **Fails on the break.** With `kept` not written, it is lost (line 123).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.210.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
