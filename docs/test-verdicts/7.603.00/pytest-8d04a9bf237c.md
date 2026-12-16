---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_rebuild_and_its_scan_are_scripts_retentions_own_through_the_typed_module
digest: 35783b8c492ab264ef9ca2b094e520517266d69f75d36b9566f03b880a99fb1a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 4e6665101
tree: dea781a20f03d71a6bbe4a5bca865bad5ade2515
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_rebuild_and_its_scan_are_scripts_retentions_own_through_the_typed_module
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, 4e6665101 (tree dea781a2), the gate's own pinned command. The author's tree was not edited.

## Break

migration_counters.py takes the rebuild and its Scan by its own sys.path insert and bare imports again (the author's cut), not through the typed module retention_tools.py. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_counters.py
+++ b/voc-datalake/scripts/workspaces/migration_counters.py
@@ -53,1 +53,3 @@
-from retention_tools import rebuild, scan_all  # this folder: scripts/retention/'s rebuild and Scan, typed
+sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'retention'))  # voc-eval2 break
+import rebuild_aggregates as rebuild  # voc-eval2 break
+from retention_common import scan_all  # voc-eval2 break
```

## Red

```
_ test_the_rebuild_and_its_scan_are_scripts_retentions_own_through_the_typed_module _
<scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py:359: in test_the_rebuild_and_its_scan_are_scripts_retentions_own_through_the_typed_module
    assert getattr(sys.modules.get('retention_tools'), 'rebuild', None) is counters.rebuild
E   AssertionError: assert None is <module 'rebuild_aggregates' from '<scratch>/voc-datalake/scripts/retention/rebuild_aggregates.py'>
E    +  where None = getattr(None, 'rebuild', None)
E    +    where None = <built-in method get of dict object at 0xe51dee1c1bc0>('retention_tools')
E    +      where <built-in method get of dict object at 0xe51dee1c1bc0> = {'sys': <module 'sys' (built-in)>, 'builtins': <module 'builtins' (built-in)>, '_frozen_importlib': <module '_frozen_importlib' (frozen)>, '_imp': <module '_imp' (built-in)>, ...}.get
E    +        where {'sys': <module 'sys' (built-in)>, 'builtins': <module 'builtins' (built-in)>, '_frozen_importlib': <module '_frozen_importlib' (frozen)>, '_imp': <module '_imp' (built-in)>, ...} = sys.modules
E    +  and   <module 'rebuild_aggregates' from '<scratch>/voc-datalake/scripts/retention/rebuild_aggregates.py'> = <module 'migration_counters' from '<scratch>/voc-datalake/scripts/workspaces/migration_counters.py'>.rebuild
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_rebuild_and_its_scan_are_scripts_retentions_own_through_the_typed_module
============================== 1 failed in 0.72s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_rebuild_and_its_scan_are_scripts_retentions_own_through_the_typed_module
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.95s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (migration_counters.py takes the rebuild and its Scan by its own sys.path insert and bare imports again (the author's cut), not through the typed module retention_tools.py.).
- **real_path**: it drives the product's own code (migration_counters.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert getattr(sys.modules.get('retention_tools'), 'rebuild', None) is counters.rebuild
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
