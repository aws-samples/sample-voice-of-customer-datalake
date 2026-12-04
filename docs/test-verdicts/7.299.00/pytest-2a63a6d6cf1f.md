---
item: 7.299.00
test: voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_prototypes_delete_in_a_workspace_removes_its_row_and_its_own_object_only
digest: c13b578175a046187e79ec81f5dc1f77c973c669f8c3ef4b63bb98a48449d896
verdict: ACCEPT
evaluator: voc-eval/225
author: voc-mp-g/author
sha: dd26f0997
tree: 65319a228d7b03d2917e76c9ae9bd02d8ce6e3ad
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A prototype's delete in a workspace (3h-S7, part 2b): its row and its own `ws/{ws}/` object go, recorded as the workspace's; its other prototypes, and the deployment's row and object of the same ids, stay.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_prototypes_delete_in_a_workspace_removes_its_row_and_its_own_object_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dd26f0997, the carry's HEAD (it descends from each item's parent).

## Break

A prototype's delete removes the deployment's object of the same ids, not the workspace's own.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -3615,7 +3615,7 @@
     """What follows a committed document delete: its prototype HTML (``workspace``'s object), the record (naming
     ``workspace``), the citing documents (``workspace``'s)."""
     if sort_key.startswith('PROTOTYPE#'):
-        _delete_prototype_html(project_id, document_id, workspace=workspace)
+        _delete_prototype_html(project_id, document_id, workspace=None)
     target = delete_target(workspace, project_id=project_id, document_id=document_id)
     record_delete(projects_table, kind='document', target=target, actor=actor)
     if revisions:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py F                 [100%]
voc-datalake/lambda/api/test/test_deletes_workspace.py:204: in test_a_prototypes_delete_in_a_workspace_removes_its_row_and_its_own_object_only
E   AssertionError: assert 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_20261127090000_aaaa0000/pr1.html' not in ['avatars/pe1/a.png', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/avatars/pe1/a.png', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototyp...W9X2Y4A5B6C7D8/prototypes/proj_20261127090000_aaaa0000/pr1.html', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/avatars/pe1/a.png']
FAILED voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_prototypes_delete_in_a_workspace_removes_its_row_and_its_own_object_only
========================= 1 failed, 1 warning in 1.09s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 1.10s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 1.00s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 1.05s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A prototypes delete in a workspace removes its row and its own object only.
- **Real path.** The real projects handler (`lambda_handler` through the suite's world, the seam on) with the real pin, prototype and document stores over the suite's moto tables and bucket; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, rows, keys and texts are the test's literals and the suite's seed, not values computed by the code under test.
- **Fails on the break.** With the break (a prototype's delete removes the deployment's object of the same ids, not the workspace's own), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/224 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.299.00 (tree 7074298d, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Judged** by voc-eval/225 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.299.00 (tree 65319a22, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
