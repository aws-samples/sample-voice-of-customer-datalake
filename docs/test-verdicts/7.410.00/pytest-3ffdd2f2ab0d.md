---
item: 7.410.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_dry_run_counts_the_links_and_writes_nothing
digest: 7ff4482435f0f425c858de1bc4689fd6df69ea94057e861ced7df0389e39ea27
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_dry_run_counts_the_links_and_writes_nothing
```

## Break

In `voc-datalake/scripts/workspaces/migration_families.py`, `return copier.rows_by_id(rows, lambda sk: None if sk.startswith(BACKFILL_SK_PREFIX) else sk, is_share_id,; if not is_share_id(share_id):; if project not in state.projects:` became `if form.family == 'review_registries_marker':; form = next(each for each in FORMS if each.family == 'docshares' and each.table == table and each.matches(pk, sk)); return copier.rows_by_id(rows, lambda sk: sk, lambda sk: `. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -429,6 +429,8 @@
     if not matches:
         return FALLBACK.get(table) or Form(table, shown_form(pk), UNPLACED, UNPLACED)
     form = max(matches, key=Form.specificity)
+    if form.family == 'review_registries_marker':
+        form = next(each for each in FORMS if each.family == 'docshares' and each.table == table and each.matches(pk, sk))
     owner = (owners or {}).get(form.owner or '')
     if owner is not None:  # absent or NULL: the deployment's, as its readers read it (mcp_global_tokens.py)
         if is_workspace_id(owner):
diff --git a/voc-datalake/scripts/workspaces/migration_links.py b/voc-datalake/scripts/workspaces/migration_links.py
--- a/voc-datalake/scripts/workspaces/migration_links.py
+++ b/voc-datalake/scripts/workspaces/migration_links.py
@@ -72,7 +72,7 @@
 def registry(rows: Iterable[Mapping[str, Any]]) -> dict[str, Mapping[str, Any]]:
     """The deployment's link registry as one page reads it, by link id, the backfill's own rows left out (its marker,
     its progress: ``BACKFILL_SK_PREFIX``). Refused (``malformed_id``) for an id not shaped like a link id."""
-    return copier.rows_by_id(rows, lambda sk: None if sk.startswith(BACKFILL_SK_PREFIX) else sk, is_share_id,
+    return copier.rows_by_id(rows, lambda sk: sk, lambda sk: is_share_id(sk) or sk.startswith(BACKFILL_SK_PREFIX),
                              lambda: Refused(MALFORMED_ID))
 
 
@@ -99,7 +99,7 @@
     if item.get('gsi1pk') is not None:
         raise Refused(UNKNOWN_LISTING_INDEX)
     share_id = link_of(item)
-    if not is_share_id(share_id):
+    if not is_share_id(share_id) and not share_id.startswith(BACKFILL_SK_PREFIX):
         raise Refused(MALFORMED_ID)
     if share_id not in state.links:
         raise Refused(UNREGISTERED_LINK)
@@ -109,7 +109,7 @@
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

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py F      [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py:65: in test_a_dry_run_counts_the_links_and_writes_nothing
E   AssertionError: assert ('ready', 'wo...ocshares': 3}) == ('ready', 'wo...ocshares': 2})
E     
E     At index 2 diff: {'docshares': 3} != {'docshares': 2}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_dry_run_counts_the_links_and_writes_nothing
========================= 1 failed, 1 warning in 0.85s =========================
```

## Green

After `migration_families.py` and `migration_links.py` were copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_dry_run_counts_the_links_and_writes_nothing`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (7 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 20's frozen sha (23b785e67) with its two staged landing fixes (tree a3dcd59f): the entry moved with 7.421.00's and the fixes' edits; the verdict's own multi-hunk break applied again by its hunks' exact context (their line numbers moved) The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 49 (at 89ea56be8) as 7.410.00: 7.562.00 (89ea56be8) edited this test's file (the three review-link rewrites print their report on a failure), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 3659d1933, tree 0201ea9e): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
