---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_cleared_plugin_the_checkout_no_longer_knows_is_still_judged
digest: d0f0fc135a50926f29d2019d891659bec2cc612a01ad2b4f45f8e5cc11494ac9
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_cleared_plugin_the_checkout_no_longer_knows_is_still_judged
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A cleared plugin is judged only while the checkout knows it: the names from the records lose this pass's cleared ones, so with known_plugins empty the cleared plugin is dropped. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -370,1 +370,1 @@
-    others = (set(store.known_plugins()) | _recorded_plugins(store, ws)) - set(digests)
+    others = (set(store.known_plugins()) | (_recorded_plugins(store, ws) - set(record.get(m2.CLEARED) or ()))) - set(digests)  # voc-eval2 break
```

## Red

```
______ test_a_cleared_plugin_the_checkout_no_longer_knows_is_still_judged ______
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py:209: in test_a_cleared_plugin_the_checkout_no_longer_knows_is_still_judged
    assert verify.verify_settings(unknown, world.ws, lambda: True).get('differences') == {'plugins': ['github_issues']}
E   AssertionError: assert None == {'plugins': ['github_issues']}
E    +  where None = <built-in method get of dict object at 0xfbb946ef1f00>('differences')
E    +    where <built-in method get of dict object at 0xfbb946ef1f00> = {'status': 'ready', 'summary': {'plugins_verified': 2, 'credentials_verified': 2}}.get
E    +      where {'status': 'ready', 'summary': {'plugins_verified': 2, 'credentials_verified': 2}} = <function verify_settings at 0xfbb95497de80>(Store(default_holder=<function store_for.<locals>.<lambda> at 0xfbb9470ce4b0>, meta=<function store_for.<locals>.<lamb...tore_for.<locals>.<lambda> at 0xfbb946ee97a0>, object_records=<function store_for.<locals>.<lambda> at 0xfbb946ee9850>), 'ws_01M9WS5T43F24D2QEAYQDXTHX0', <function test_a_cleared_plugin_the_checkout_no_longer_knows_is_still_judged.<locals>.<lambda> at 0xfbb946f1e770>)
E    +        where <function verify_settings at 0xfbb95497de80> = <module 'migration_verify' from '<scratch>/voc-datalake/scripts/workspaces/migration_verify.py'>.verify_settings
E    +        and   'ws_01M9WS5T43F24D2QEAYQDXTHX0' = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xfbb9470ce4b0>, meta=<function store_fo... ssm=<botocore.client.SSM object at 0xfbb955a53620>, secrets=<botocore.client.SecretsManager object at 0xfbb94f2bae40>).ws
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_cleared_plugin_the_checkout_no_longer_knows_is_still_judged
============================== 1 failed in 1.48s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_cleared_plugin_the_checkout_no_longer_knows_is_still_judged
============================== 1 passed in 1.41s ===============================
```

```
============================== 1 passed in 1.40s ===============================
```

```
============================== 1 passed in 1.34s ===============================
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
