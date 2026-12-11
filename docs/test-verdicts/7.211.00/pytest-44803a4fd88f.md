---
item: 7.211.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py::test_the_flag_on_a_kept_claim_survives_pack_json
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py::test_the_flag_on_a_kept_claim_survives_pack_json
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at f4f68aac1, the carry's base.

## Break

pack.json drops the flag's `since` (the version it is against). (Refitted at train 47's (A), 688a5a0a4: A flag's json moved into _pair_json (shared with reworded); to_json drops `since` from the flagged pairs only, as the original did, in a statement of its own.)

```diff
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -718,4 +718,5 @@
-def to_json(pack: Pack) -> dict[str, Any]:
-    return {'schema': PACK_SCHEMA, 'package': pack.package,
-            'documents': {kind: [_note_json(n) for n in pack.documents.get(kind, ())] for kind in KINDS},
-            'flagged': [_pair_json(f) for f in pack.flagged],
+def to_json(pack: Pack) -> dict[str, Any]:
+    flagged = [{name: value for name, value in _pair_json(f).items() if name != 'since'} for f in pack.flagged]
+    return {'schema': PACK_SCHEMA, 'package': pack.package,
+            'documents': {kind: [_note_json(n) for n in pack.documents.get(kind, ())] for kind in KINDS},
+            'flagged': flagged,
```

## Red

```
_______________ test_the_flag_on_a_kept_claim_survives_pack_json _______________
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py:88: in test_the_flag_on_a_kept_claim_survives_pack_json
    assert from_json(to_json(refreshed)).flagged == refreshed.flagged
E   AssertionError: assert (Flagged(clai...pposed=True),) == (Flagged(clai...pposed=True),)
E     
E     At index 0 diff: Flagged(claim=Note(kind='convention', package='packages/web', claim='None of the operations validate their inputs.', citations=('packages/web/src/app.ts:3',), subject='input validation', author='', refused=0), edit=Note(kind='convention', package='packages/web', claim='Only divide() validates its input.', citations=('packages/web/src/app.ts:12',), subject='input validation', author='', refused=0), since=0, opposed=True) != Flagged(claim=Note(kind='convention', package='packages/web', claim='None of the operations validate their inputs.', citations=('pac...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py::test_the_flag_on_a_kept_claim_survives_pack_json
============================== 1 failed in 0.36s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py::test_the_flag_on_a_kept_claim_survives_pack_json
============================== 1 passed in 0.35s ===============================
```

```
============================== 1 passed in 0.34s ===============================
```

```
============================== 1 passed in 0.33s ===============================
```

## Reasons

- **Tests the item.** A flag on a kept claim reads back from pack.json as it was written.
- **Real path.** The real `reduce_package`, `apply_edits`, `render` and the pack's JSON, on fixed notes: the module's own edges.
- **Not a tautology.** The expected claims, flags and texts are literals of the test, not values the code under test computed.
- **Fails on the break.** With `since` dropped, the flag read back is not the flag written.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/112 on the carry of 7.176.00 as 7.211.00 (tree 696eed69, at 01dde8fe1), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/116 on the carry of voc-mp-b's 4b2f8e1ae as 7.213.02 (tree b9be0b35, at f4f68aac1): three tests added to this file moved its digest, this test's body unchanged; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.211.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
