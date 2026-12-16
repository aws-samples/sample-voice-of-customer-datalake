---
item: 7.523.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_pins_the_deployment_still_holds_keep_a_pin_form_whatever_the_steps_order
digest: 9b91676b30a66f399a7499a6fd9ec4f8ee2b4a810dab2593d9eb20403202de24
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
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

(Registered under 7.523.00 too, as the replacement of its retired `test_pins_only_in_the_deployment_never_keep_a_pin_form_whose_pins_copy_is_empty`: the same run, judged on 7.532.00's fix revert.) 3h-M3, M3's delta-gone step (7.563.00, landed as 7.532.00; voc-lead's 23:19 (3), kind fix proposed): the pins rule no longer depends
on the copy steps' order (a gone pin form is kept while the deployment still holds its pins, not only default's copy of
them); a judging walk's refused verdict is judged again by the next run once its cause is gone, instead of keeping every
rerun of its freeze stopped; a deleted form's copy leaves no routing row.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_pins_the_deployment_still_holds_keep_a_pin_form_whatever_the_steps_order
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 39 tree (b00a9ee68), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The judge counts a gone pin form whose pins the deployment holds as pins_kept, but deletes its copy anyway.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3896,7 +3896,7 @@
         if not store.source_exists(table, copy[copier.MIGRATED_FROM]):
             counted = f'{family}{NO_TTL}' if family in EXPIRES_BY_TTL and not _has_ttl(copy) else family
             if family == 'feedback_forms' and _pins_kept(store, ws, table, copy[copier.MIGRATED_FROM]):
-                counted = f'{family}{PINS_KEPT}'
+                counted = f'{family}{PINS_KEPT}'; store.delete_copy(table, copy)  # voc-eval break
             if family == 'library' and _chunks_kept(store, table, copy[copier.MIGRATED_FROM]):
                 counted = f'{family}{CHUNKS_KEPT}'
             if family == PERSONA_LIBRARY and _library_persona(copy[copier.MIGRATED_FROM]) is None:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py:159: in test_pins_the_deployment_still_holds_keep_a_pin_form_whatever_the_steps_order
E   AssertionError: assert ('WS#ws_01M9ZBJH4MV4437TBA0GXC8DR3#FEEDBACK_FORM', 'FORM#pf_0123456789abcdef') in set()
E    +  where set() = _copies(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xe39a58a7f270>, meta=<function store_fo...oc-projects'), 'voc-radar': dynamodb.Table(name='voc-radar'), 'voc-watermarks': dynamodb.Table(name='voc-watermarks')}))
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_pins_the_deployment_still_holds_keep_a_pin_form_whatever_the_steps_order
========================= 1 failed, 1 warning in 0.99s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py .       [100%]
========================= 1 passed, 1 warning in 1.01s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py .       [100%]
========================= 1 passed, 1 warning in 1.01s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py .       [100%]
========================= 1 passed, 1 warning in 1.03s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: the test's own assertions, as it names its rule: pins the deployment still holds keep a pin form whatever the steps order.
- **real_path**: the migration copy's own delta-gone step (`scripts/workspaces/migrate_copy.py`: the judging walk, its checkpoints, `gone_verdict` and the pins rule) in M3's delta pass, through the store's real wiring on moto.
- **fails_on_break**: with the fix reverted (the break above), the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The earlier verdict's rule no longer reaches this test's own assertion today, so the Break is another rule this test pins; the Red and Green above are this run's.
