---
item: 7.531.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py::test_a_copy_row_whose_key_is_not_its_sources_is_refused_before_any_delete
digest: 07d9202716f3a18f7f45be6367d69735d62e346f2a0a86faaf2ec01ea25d2986
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: b00a9ee68
tree: ce31f8918d37edb802b39cb820b2dfe80f697a53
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py::test_a_copy_row_whose_key_is_not_its_sources_is_refused_before_any_delete
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 39 tree (b00a9ee68), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The copy row's key is held to its source's partition only, not its sort key, so a copy at PERSONA#per_a naming per_x as its source passes. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3840,1 +3840,1 @@
-    if (there.get('pk'), there.get('sk')) != (f"{copier.default_prefix(ws)}{source.get('pk')}", source.get('sk')):
+    if there.get('pk') != f"{copier.default_prefix(ws)}{source.get('pk')}":
```

## Red

```
__ test_a_copy_row_whose_key_is_not_its_sources_is_refused_before_any_delete ___
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py:222: in test_a_copy_row_whose_key_is_not_its_sources_is_refused_before_any_delete
    assert (report['status'], report.get('reason')) == ('refused', 'object_elsewhere')
E   AssertionError: assert ('ready', None) == ('refused', '...ct_elsewhere')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py::test_a_copy_row_whose_key_is_not_its_sources_is_refused_before_any_delete
============================== 1 failed in 1.29s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py::test_a_copy_row_whose_key_is_not_its_sources_is_refused_before_any_delete
============================== 1 passed in 1.13s ===============================
```

```
============================== 1 passed in 1.40s ===============================
```

```
============================== 1 passed in 1.10s ===============================
```

## Reasons

- **tests_item**: A copy whose key is not its source's is refused object_elsewhere and per_a's live copies (2 and 1 versions) stay.
- **real_path**: the migration copy's own delta-gone step for the company personas (`scripts/workspaces/migrate_copy.py`) and its object reads and deletes (`scripts/workspaces/migration_row_objects.py`), on moto with a versioned bucket; for the delta world's own test, `lambda/shared/test/delta_world.py`.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
