---
item: 7.558.00
test: voc-datalake/lambda/api/test/test_participant_links_race.py::test_a_link_route_with_no_delete_links_as_before
digest: 8a109cfbdfaf3cb631b982ab2ef28e11e5b81156aa52f6a1daeb096856ecab4f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 6e6183324
tree: efe02c9095a2b9b3449a425d4e8d76243543cb97
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's delete removes its participant links (7.558.00, voc-mp-h, TENETS.md D5): the delete takes every link of
the project (its list's and people's `project_ids` forgotten first, so a rerun finishes), a link a writer puts while
the delete runs is taken back (each writer reads again whether the project stands), a delete stopped at its links stays
deleting and its retry finishes them, a workspace's delete never reaches the deployment's links; a backfill script
removes the links of deletes finished before this release, dry run first and `--apply` only with an operator and an
audit row; M3's delta copies a deleted project's links as a route of its own.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participant_links_race.py::test_a_link_route_with_no_delete_links_as_before
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 48 tree at 6e6183324 with its landing fix staged (tree efe02c90). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The link route answers 404 when the links stand (the check's answer inverted). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/participants_ask_routes.py
+++ b/voc-datalake/lambda/shared/participants_ask_routes.py
@@ -148,1 +148,1 @@
-    if not link_while_live(table, project_id, targets, sub, stands=lambda: deployment_project_stands(project_id)):
+    if link_while_live(table, project_id, targets, sub, stands=lambda: deployment_project_stands(project_id)):
```

## Red

```
_______________ test_a_link_route_with_no_delete_links_as_before _______________
<scratch>/voc-datalake/lambda/api/test/test_participant_links_race.py:68: in test_a_link_route_with_no_delete_links_as_before
    ok(lambda_context, 'POST', f'/participants/projects/{PUBLIC_PROJECT}', body={'list_ids': [list_id['list_id']]})
<scratch>/voc-datalake/lambda/api/test/engagement_fixtures.py:155: in ok
    raise AssertionError(f'{method} {path} answered {status}: {body}')
E   AssertionError: POST /participants/projects/proj-public answered 404: {'success': False, 'error': 'Project not found'}
FAILED <scratch>/voc-datalake/lambda/api/test/test_participant_links_race.py::test_a_link_route_with_no_delete_links_as_before
============================== 1 failed in 0.74s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_participant_links_race.py::test_a_link_route_with_no_delete_links_as_before
============================== 1 passed in 0.70s ===============================
```

```
============================== 1 passed in 0.69s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

## Reasons

- **tests_item**: With no delete the link POST answers 200 and the list is linked.
- **real_path**: the participant links' own code (`lambda/shared/participants_lists.py`, the project delete in `lambda/shared/projects.py`, the link routes, `scripts/projects/` backfill, `migrate_copy.py`'s delta) through their real wiring on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
