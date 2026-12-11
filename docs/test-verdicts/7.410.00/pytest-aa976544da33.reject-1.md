---
item: 7.410.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_deleted_projects_link_on_its_own_page_is_refused[True]
digest: 35d0e7d2f4aba0afc4bd993302b74111349210c97ad21359150a5d388e2af0c5
verdict: REJECT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: false
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the review links (the voc-projects wave, P3): each deployment review link and its registry row into default, the registry row put first.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_deleted_projects_link_on_its_own_page_is_refused[True]'
```

## Break

The earlier verdict's own Break, applied to the files as they are now (the scratch tree made equal to 688a5a0a4); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index af9384bfa..71a8cdc89 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1405,7 +1405,7 @@ def _deleted_in_the_deployment(store: Store, project: str) -> bool:
     """Whether the deployment deleted ``project``: its ``META`` a tombstone (shared/project_writes.py
     ``is_project_tombstone``), or gone."""
     meta = store.read_source(PROJECTS_TABLE, project_meta_key(project, workspace=None))  # deployment: the source's
-    return meta is None or is_project_tombstone(dict(meta))
+    return meta is None  # voc-eval3 break
 
 
 def _links_read(step: str, guard: PageGuard) -> link_rules.LinkState | None:
```

## Red

```
started at load 141
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py:286: in test_a_deleted_projects_link_on_its_own_page_is_refused
E   KeyError: 'reason'
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_deleted_projects_link_on_its_own_page_is_refused[True]
========================= 1 failed, 1 warning in 1.10s =========================
RESTORED-IDENTICAL
```

## Reasons

- **fails_on_break (false): red, but never at its own assertion.** The test reads `report['reason']` before it checks the report's status, and its rule broken (a project whose META is a tombstone counted as deleted) means `check_row` refuses nothing, so the step copies and its report holds no `reason`. So on this Break, and on any break of the same rule, it ends in a KeyError before its assertion, as above: it cannot show its rule failing.
- **The fix (a test change, so the author's):** read `report.get('reason')` in the assertion, as 7.537.00's undo tests and 7.533.00's resume test now do. Then this Break fails at the assertion, and I record it again.
- **Found** by voc-eval/248 replaying a pick of train 47's carry audit (seed 3103afb7…). The earlier verdict passed when the product code still answered a `reason` on this path; the code moved since.
