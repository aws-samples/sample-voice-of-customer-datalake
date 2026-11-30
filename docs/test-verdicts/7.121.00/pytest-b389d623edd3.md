---
item: 7.121.00
test: voc-datalake/lambda/api/test/test_persona_grounding_workspace.py::test_a_members_refresh_writes_their_workspaces_persona_only
digest: 8835967dfa349ff7e771fbbf656b9405695f2f2fc0f2241f3f709e7a43fffffe
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e47b74861
tree: aa1cb7fd51fd98c0428bf6f0d1922a75d80aa24d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The personas' evidence (the pack, its freshness and the refresh) takes the request's workspace through 7.103.00's seam (3h-S3c part 2): with the seam on, a workspace's pack quotes only its own reviews, follows its own project's filters and its own copy of a cited review, its freshness counts only its own reviews, a refresh writes only its own persona, and another workspace's member or a non-member gets the one 404 before any read. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_persona_grounding_workspace.py::test_a_members_refresh_writes_their_workspaces_persona_only
```

Every run below is this command, run from the root of a scratch tree whose files were written from the staged blobs
of the change (tree 0c65aa10 on 6df974e61, `git show :PATH`), on Python 3.15.2. The author's tree was not edited.

## Break

The refresh's write goes to the deployment's persona key again (its reads stay A's).

```diff
diff --git a/voc-datalake/lambda/shared/persona_grounding.py b/voc-datalake/lambda/shared/persona_grounding.py
--- a/voc-datalake/lambda/shared/persona_grounding.py
+++ b/voc-datalake/lambda/shared/persona_grounding.py
@@ -490,7 +490,7 @@
     same = '#created_at = :created' if isinstance(created, str) else 'attribute_not_exists(#created_at)'
     try:
         reader.projects_table.update_item(
-            Key=_persona_key(project_id, persona_id, workspace=workspace),
+            Key=_persona_key(project_id, persona_id, workspace=None),
             # The placeholders are the attributes' own names, so the export's static view reads them as stored.
             UpdateExpression='SET #evidence_updates = :updates, #evidence_refreshed_at = :at',
             # The same persona as read (its generation time) and the same refreshes: else another write came between.
```

## Red

```
_________ test_a_members_refresh_writes_their_workspaces_persona_only __________
<scratch>/voc-datalake/lambda/api/test/test_persona_grounding_workspace.py:233: in test_a_members_refresh_writes_their_workspaces_persona_only
    assert (status, answer.get('added')) == (200, 1)
E   assert (409, None) == (200, 1)
E     
E     At index 0 diff: 409 != 200
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_persona_grounding_workspace.py::test_a_members_refresh_writes_their_workspaces_persona_only
============================== 1 failed in 0.79s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_persona_grounding_workspace.py::test_a_members_refresh_writes_their_workspaces_persona_only
============================== 1 passed in 0.74s ===============================
```

```
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.73s ===============================
```

## Reasons

- **Tests the item.** A's refresh must answer what it added and write A's persona only, the deployment's and B's unchanged. Broken, the refresh does not answer as one that wrote A's persona: the failure is inside the assertion statement at line 233 (no `added` in the answer). Nit for the author, not blocking: `answer.get('added')` would show the tuple.
- **Real path.** The projects API's grounding routes run end to end through the seam, the workspace resolver, the
  project gate and `shared/persona_grounding.py` over a moto table (the store edge, with each scope's own persona and
  reviews); the seam's `RESOLVE` is turned on by the fixture (off in the seam-off case), as the flip will.
- **Not a tautology.** The texts, counts and rows asserted are the fixture's literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 22 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded.** Moved to 328e8c631 (tree ab7912ea) when this release was carried onto origin: its test file, the suite it imports and every product file of the break are byte-identical to the tree judged (0c65aa10), so the break, the red and the greens above stand.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
