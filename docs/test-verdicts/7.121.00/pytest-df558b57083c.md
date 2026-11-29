---
item: 7.121.00
test: voc-datalake/lambda/api/test/test_persona_grounding_workspace.py::test_a_members_freshness_counts_their_workspaces_reviews_only
digest: 9892c94662e21f7e07a86578c4c293ef06c4294cb894030e5722e200eb245824
verdict: ACCEPT
evaluator: voc-eval/27
author: voc-mp-d/author
sha: 6f8c7adfb
tree: aa58ee1ba56c35196f766033e2ce2af146c68cda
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_persona_grounding_workspace.py::test_a_members_freshness_counts_their_workspaces_reviews_only
```

Every run below is this command, run from the root of a scratch tree whose files were written from the staged blobs
of the change (tree 0c65aa10 on 6df974e61, `git show :PATH`), on Python 3.15.2. The author's tree was not edited.

## Break

The fresh walk reads the deployment's by-date partitions again, whatever the scope.

```diff
diff --git a/voc-datalake/lambda/shared/persona_grounding.py b/voc-datalake/lambda/shared/persona_grounding.py
--- a/voc-datalake/lambda/shared/persona_grounding.py
+++ b/voc-datalake/lambda/shared/persona_grounding.py
@@ -323,7 +323,7 @@
     ``stop_after`` (0: never) ends the walk once that many matched: a pack needs its newest candidates only, a count
     needs them all.
     """
-    partitions = (Partition(FEEDBACK_BY_DATE_INDEX, Key('gsi1pk').eq(date_partition(workspace, day)), dated=True)
+    partitions = (Partition(FEEDBACK_BY_DATE_INDEX, Key('gsi1pk').eq(date_partition(None, day)), dated=True)
                   for day in _days(reader, match.day))
     pool = read_pool(reader.feedback_table, partitions, budget=budget, stop_after=stop_after,
                      admit=lambda row: match.admits(row, reader.scope) and row.get('feedback_id') not in skip)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_grounding_workspace.py F       [100%]
voc-datalake/lambda/api/test/test_persona_grounding_workspace.py:226: in test_a_members_freshness_counts_their_workspaces_reviews_only
E   assert (200, 2) == (200, 1)
E     At index 1 diff: 2 != 1
FAILED voc-datalake/lambda/api/test/test_persona_grounding_workspace.py::test_a_members_freshness_counts_their_workspaces_reviews_only
========================= 1 failed, 1 warning in 0.90s =========================
```

## Green

After `persona_grounding.py` was copied back and compared byte-identical to the staged blob:

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_grounding_workspace.py .       [100%]
========================= 1 passed, 1 warning in 1.16s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_grounding_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_grounding_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

(The one warning is the hypothesis plugin's note about `norecursedirs`, the same on every test of the suite.)

## Reasons

- **Tests the item.** A's freshness must count A's one review since the persona's generation. Broken, it counts the deployment's two (line 226).
- **Real path.** The projects API's grounding routes run end to end through the seam, the workspace resolver, the
  project gate and `shared/persona_grounding.py` over a moto table (the store edge, with each scope's own persona and
  reviews); the seam's `RESOLVE` is turned on by the fixture (off in the seam-off case), as the flip will.
- **Not a tautology.** The texts, counts and rows asserted are the fixture's literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 22 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded.** Moved to 328e8c631 (tree ab7912ea) when this release was carried onto origin: its test file, the suite it imports and every product file of the break are byte-identical to the tree judged (0c65aa10), so the break, the red and the greens above stand.
- **Judged again** (voc-eval/27, tree aa58ee1b: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/shared/persona_grounding.py) red at line 226, green 3/3 (1.03, 0.94, 1.00 s).
