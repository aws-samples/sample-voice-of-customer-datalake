---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participants.py::test_a_projects_links_are_left_for_the_projects_copy
digest: 0c690331685e1382f7b2fd42295110226a381e9e10472c984c235ab51331aaa6
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 4346cfeeda48c35478e65ac259bfc09d0c5d05ab
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2 #5 and #6: the migration's copy into default of a person's objectives (`USERCTX#{sub}` / `config` only; their preferences stay the deployment's) and of the participants (people, address guards, lists and memberships, their listing index rewritten), each partition listed in its store's own index before its rows (the listing-row hook), and a row the index cannot take refusing the step before any write; a project's links are left for the projects' copy.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_participants.py::test_a_projects_links_are_left_for_the_projects_copy
```

## Break

A project's links are copied by the participants step: B10's relabel together with the participants rule's unlisted-partition refusal dropped (`migrate_copy.py`), so nothing stops them. In my scratch tree at train 4's frozen sha (4346cfeed, voc-mp-work's HEAD); restored and checked byte for byte. (Made in the code that reads the forms, not in the `*_forms(...)` line itself: the gate's diff reader takes a line starting with `*` for a comment line and refused that break as comments only.)

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 8ee0b0409..fbcd42333 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -526,7 +526,6 @@ def participants_item(item: dict[str, Any]) -> dict[str, Any]:
     index = item.get('gsi1pk')
     if index is not None and str(index).split('#', 2)[-1] not in PARTICIPANT_LISTING_INDEXES:
         raise copier.ItemRefused('participants', UNKNOWN_LISTING_INDEX)
-    _listed_or_refused('voc-participants', 'participants', item)
     return item
 
 
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
index b023d053c..ff0da60ce 100644
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -261,6 +261,8 @@ def classify(table: str, pk: str, sk: str = '', owners: Mapping[str, object] | N
     if not matches:
         return FALLBACK.get(table) or Form(table, shown_form(pk), UNPLACED, UNPLACED)
     form = max(matches, key=Form.specificity)
+    if form.family == 'projects' and form.table == 'voc-participants':
+        form = Form(form.table, form.key, 'participants', form.kind, form.personal, form.sk, form.owner)
     owner = (owners or {}).get(form.owner or '')
     if owner is not None:  # absent or NULL: the deployment's, as its readers read it (mcp_global_tokens.py)
         if is_workspace_id(owner):
```

## Red

The three test files run on this break (6 of 27 red); this test's section, red at its own assertion:

```
_____________ test_a_projects_links_are_left_for_the_projects_copy _____________
voc-datalake/lambda/shared/test/test_migrate_copy_participants.py:99: in test_a_projects_links_are_left_for_the_projects_copy
    assert not any('PROJECT#' in pk for pk, _sk in _defaults(deployment))
E   assert not True
E    +  where True = any(<generator object test_a_projects_links_are_left_for_the_projects_copy.<locals>.<genexpr> at 0xe935f7f48d60>)

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participants.py::test_a_projects_links_are_left_for_the_projects_copy
========================= 6 failed, 21 passed in 3.32s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_participants.py .      [100%]

============================== 1 passed in 0.59s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participants.py .      [100%]

============================== 1 passed in 0.56s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participants.py .      [100%]

============================== 1 passed in 0.58s ===============================
```

## Reasons

A project's links (`PROJECT#`) are never copied by the participants step: default's hard delete reaches them only through voc-projects' registry. Red when they are a participants form and nothing refuses them (B10 alone is still held by the unlisted-partition refusal).
