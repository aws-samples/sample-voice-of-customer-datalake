---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_cleared_plugin_the_checkout_no_longer_knows_is_still_judged
digest: 351afe1ebb62340fabe4dec96ef8af9d9b6a877ade38ec39bc4bbb591f24c467
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: a21d6448c
tree: e11753dcf04c1787d0ce212e5520c8bbcd665b41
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_cleared_plugin_the_checkout_no_longer_knows_is_still_judged
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A cleared plugin is judged only while the checkout knows it: the names from the records lose this pass's cleared ones, so with known_plugins empty the cleared plugin is dropped. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_verify.py b/voc-datalake/scripts/workspaces/migration_verify.py
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -381,7 +381,7 @@
     the step names, ``_recorded_plugins``: what an earlier pass put or cleared): by plugin id, never a value. A value
     default's reader refuses differs."""
     digests: Mapping[str, Any] = record['digests']
-    others = (set(store.known_plugins()) | _recorded_plugins(store, ws)) - set(digests)
+    others = (set(store.known_plugins()) | (_recorded_plugins(store, ws) - set(record.get(m2.CLEARED) or ()))) - set(digests)  # voc-eval2 break
     differ = [plugin for plugin, digest in digests.items()
               if not _same(digest_key, _read(lambda plugin=plugin: store.default_plugin_values(ws, plugin)), digest)]
     for plugin in others:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_settings.py F      [100%]
voc-datalake/lambda/shared/test/test_migration_verify_settings.py:210: in test_a_cleared_plugin_the_checkout_no_longer_knows_is_still_judged
E   AssertionError: assert None == {'plugins': ['github_issues']}
E    +  where None = <built-in method get of dict object at 0xec3d96004140>('differences')
E    +    where <built-in method get of dict object at 0xec3d96004140> = {'status': 'ready', 'summary': {'plugins_verified': 2, 'credentials_verified': 2}}.get
E    +      where {'status': 'ready', 'summary': {'plugins_verified': 2, 'credentials_verified': 2}} = <function verify_settings at 0xec3d98b60040>(Store(default_holder=<function store_for.<locals>.<lambda> at 0xec3d8cf52f00>, meta=<function store_for.<locals>.<lamb...tore_for.<locals>.<lambda> at 0xec3d8cf6a1f0>, object_records=<function store_for.<locals>.<lambda> at 0xec3d8cf6a2a0>), 'ws_01MA1X
E    +        where <function verify_settings at 0xec3d98b60040> = <module 'migration_verify' from 'voc-datalake/scripts/workspaces/migration_verify.py'>.verify_settings
E    +        and   'ws_01MA1XZ811S3K30FR1XT8ZBM37' = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xec3d8cf52f00>, meta=<function store_fo... ssm=<botocore.client.SSM object at 0xec3d9531e510>, secrets=<botocore.client.SecretsManager object at 0xec3d9531f620>).ws
FAILED voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_cleared_plugin_the_checkout_no_longer_knows_is_still_judged
========================= 1 failed, 1 warning in 1.30s =========================
```

## Green

After `migration_verify.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_settings.py .      [100%]
========================= 1 passed, 1 warning in 1.22s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_settings.py .      [100%]
========================= 1 passed, 1 warning in 1.22s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_settings.py .      [100%]
========================= 1 passed, 1 warning in 1.26s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a cleared plugin is judged only while the checkout knows it: the names from the records lose this pass's cleared ones, so with known_plugins empty the cleared plugin is dropped.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: line 209: assert verify.verify_settings(unknown, world.ws, lambda: True).get('differences') == {'plugins': ['github_issues']} fails (the answer is ready, .get gives None).
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's final carry (at a21d6448c, tree e11753dc), for its own evaluator, voc-eval2: train 7.610.00's final carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
