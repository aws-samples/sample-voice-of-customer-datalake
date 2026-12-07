---
item: 7.410.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_the_marker_and_another_workspaces_route_are_not_this_steps_and_no_route_is_written
digest: 9658127a46498196946c6b87772c5a489c6b5a05a343b4738b48f94f4f5246ad
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: a2c912d0554c7f5fe37f77345fa5c3a9979cb2fa
tree: 80f07eda920e787a1b18f19533501e48bfb1c330
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the review links (the voc-projects wave, P3): each deployment review link and its registry row into default, the registry row put first.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_the_marker_and_another_workspaces_route_are_not_this_steps_and_no_route_is_written
```

## Break

In `voc-datalake/scripts/workspaces/migration_families.py`, `return copier.rows_by_id(rows, lambda sk: None if sk.startswith(BACKFILL_SK_PREFIX) else sk, is_share_id,; if not is_share_id(share_id):; if project not in state.projects:` became `if form.family == 'review_registries_marker':; form = next(each for each in FORMS if each.family == 'docshares' and each.table == table and each.matches(pk, sk)); return copier.rows_by_id(rows, lambda sk: sk, lambda sk: `. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
index 207af3a49..2598fab90 100644
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -347,6 +347,8 @@ def classify(table: str, pk: str, sk: str = '', owners: Mapping[str, object] | N
     if not matches:
         return FALLBACK.get(table) or Form(table, shown_form(pk), UNPLACED, UNPLACED)
     form = max(matches, key=Form.specificity)
+    if form.family == 'review_registries_marker':
+        form = next(each for each in FORMS if each.family == 'docshares' and each.table == table and each.matches(pk, sk))
     owner = (owners or {}).get(form.owner or '')
     if owner is not None:  # absent or NULL: the deployment's, as its readers read it (mcp_global_tokens.py)
         if is_workspace_id(owner):
diff --git a/voc-datalake/scripts/workspaces/migration_links.py b/voc-datalake/scripts/workspaces/migration_links.py
index da092e919..ac4f37ca1 100644
--- a/voc-datalake/scripts/workspaces/migration_links.py
+++ b/voc-datalake/scripts/workspaces/migration_links.py
@@ -68,7 +68,7 @@ class Refused(copier.ItemRefused):
 def registry(rows: Iterable[Mapping[str, Any]]) -> dict[str, Mapping[str, Any]]:
     """The deployment's link registry as one page reads it, by link id, the backfill's own rows left out (its marker,
     its progress: ``BACKFILL_SK_PREFIX``). Refused (``malformed_id``) for an id not shaped like a link id."""
-    return copier.rows_by_id(rows, lambda sk: None if sk.startswith(BACKFILL_SK_PREFIX) else sk, is_share_id,
+    return copier.rows_by_id(rows, lambda sk: sk, lambda sk: is_share_id(sk) or sk.startswith(BACKFILL_SK_PREFIX),
                              lambda: Refused(MALFORMED_ID))
 
 
@@ -95,7 +95,7 @@ def check_row(item: Mapping[str, Any], state: LinkState) -> None:
     if item.get('gsi1pk') is not None:
         raise Refused(UNKNOWN_LISTING_INDEX)
     share_id = link_of(item)
-    if not is_share_id(share_id):
+    if not is_share_id(share_id) and not share_id.startswith(BACKFILL_SK_PREFIX):
         raise Refused(MALFORMED_ID)
     if share_id not in state.links:
         raise Refused(UNREGISTERED_LINK)
@@ -105,7 +105,7 @@ def check_row(item: Mapping[str, Any], state: LinkState) -> None:
                                               for name in ('project_id', 'series_id'))):
         raise Refused(UNKNOWN_LINK_ROW)
     project = registered.get('project_id')
-    if project not in state.projects:
+    if project not in state.projects and not share_id.startswith(BACKFILL_SK_PREFIX):
         raise Refused(ORPHAN_REVIEW_LINK)
     if project in state.deleted:
         raise Refused(DELETED_PROJECT_LINK)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_the_marker_and_another_workspaces_route_are_not_this_steps_and_no_route_is_written _
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py:90: in test_the_marker_and_another_workspaces_route_are_not_this_steps_and_no_route_is_written
    assert not any(sk == 'MIGRATION#review-registries' for pk, sk in copies_of(deployment, deployment.projects))
E   assert not True
E    +  where True = any(<generator object test_the_marker_and_another_workspaces_route_are_not_this_steps_and_no_route_is_written.<locals>.<genexpr> at 0xeecff143bae0>)

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_the_marker_and_another_workspaces_route_are_not_this_steps_and_no_route_is_written
========================= 7 failed, 32 passed in 8.63s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 1.12s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 0.96s ===============================
```

## Reasons

Routing a link to default is M3's: the deployment's link row keeps serving, untouched, until the mark. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (7 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
