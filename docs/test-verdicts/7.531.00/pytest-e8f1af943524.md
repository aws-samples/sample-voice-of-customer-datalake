---
item: 7.531.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py::test_a_persona_copy_changed_since_the_walk_stops_the_family_before_any_delete
digest: e9ce2e6cacb0f247dc371d25d3ecae3fe488a21107a0d08e377e7d5a59d8b82a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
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

3h-M3, M3's delta for company personas (7.559.00, landed as 7.531.00; voc-lead's 09:36 12-09 (3)): a gone persona's avatars' copies
go first, then its row, as the deployment's own persona delete sweeps its folder; every key in default's avatars folder
of the persona (at most 100) is judged by its newest version's owner stamp, all read before the first delete: stamped
as the library's (or markers alone) deleted with every version and recorded contentless, another project's or none
kept; a refused HEAD stops M3 by name; a gone `META` or a malformed persona row stops M3; M3 never reads or touches the
deployment's own objects for personas. With f949d4a93's delta test world built from the walk.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py::test_a_persona_copy_changed_since_the_walk_stops_the_family_before_any_delete
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 39 tree (b00a9ee68), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The gone persona's copy is read again without being held to the copy the walk read. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4290,1 +4290,1 @@
-    there = _still_the_copy_read(store, table, copy, PERSONA_LIBRARY)
+    there = dict(store.read_copy(table, copy))
```

## Red

```
_ test_a_persona_copy_changed_since_the_walk_stops_the_family_before_any_delete _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py:260: in test_a_persona_copy_changed_since_the_walk_stops_the_family_before_any_delete
    assert (report['status'], report.get('reason'), report.get('family')) == (
E   AssertionError: assert ('ready', None, None) == ('refused', '...any_personas')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py::test_a_persona_copy_changed_since_the_walk_stops_the_family_before_any_delete
============================== 1 failed in 1.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py::test_a_persona_copy_changed_since_the_walk_stops_the_family_before_any_delete
============================== 1 passed in 1.02s ===============================
```

```
============================== 1 passed in 1.18s ===============================
```

```
============================== 1 passed in 1.03s ===============================
```

## Reasons

- **tests_item**: A persona copy changed since the walk stops refused/family_differs/company_personas, its avatar copies kept.
- **real_path**: the migration copy's own delta-gone step for the company personas (`scripts/workspaces/migrate_copy.py`) and its object reads and deletes (`scripts/workspaces/migration_row_objects.py`), on moto with a versioned bucket; for the delta world's own test, `lambda/shared/test/delta_world.py`.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
