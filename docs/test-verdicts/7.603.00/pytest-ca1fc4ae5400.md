---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_plugin_only_an_earlier_record_names_is_judged_though_the_checkout_forgot_it
digest: e42f7701b7a5df495a97ffc5b4b5249d4904c7de191be51e4c275958d2a5c5b4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_plugin_only_an_earlier_record_names_is_judged_though_the_checkout_forgot_it
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The plugins judged for holding none are only the checkout's, never the ones an earlier record of the step names (_recorded_plugins taken out of others). In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -384,1 +384,1 @@
-    others = (set(store.known_plugins()) | _recorded_plugins(store, ws)) - set(digests)
+    others = set(store.known_plugins()) - set(digests)  # voc-eval2 break: the plugins the step's records name left out
```

## Red

```
_ test_a_plugin_only_an_earlier_record_names_is_judged_though_the_checkout_forgot_it _
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py:221: in test_a_plugin_only_an_earlier_record_names_is_judged_though_the_checkout_forgot_it
    assert verify.verify_settings(unknown, passed.ws, lambda: True).get('differences') == {'plugins': ['github_issues']}
E   AssertionError: assert None == {'plugins': ['github_issues']}
E    +  where None = <built-in method get of dict object at 0xfbd8f5132740>('differences')
E    +    where <built-in method get of dict object at 0xfbd8f5132740> = {'status': 'ready', 'summary': {'plugins_verified': 2, 'credentials_verified': 2}}.get
E    +      where {'status': 'ready', 'summary': {'plugins_verified': 2, 'credentials_verified': 2}} = <function verify_settings at 0xfbd900d2e090>(Store(default_holder=<function store_for.<locals>.<lambda> at 0xfbd8f512a770>, meta=<function store_for.<locals>.<lamb...tore_for.<locals>.<lambda> at 0xfbd8f513da60>, object_records=<function store_for.<locals>.<lambda> at 0xfbd8f513db10>), 'ws_01M9ZBJH0ZPX6E6JK9XQFVZFBQ', <function test_a_plugin_only_an_earlier_record_names_is_judged_though_the_checkout_forgot_it.<locals>.<lambda> at 0xfbd8f7962cf0>)
E    +        where <function verify_settings at 0xfbd900d2e090> = <module 'migration_verify' from '<scratch>/voc-datalake/scripts/workspaces/migration_verify.py'>.verify_settings
E    +        and   'ws_01M9ZBJH0ZPX6E6JK9XQFVZFBQ' = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xfbd8f512a770>, meta=<function store_fo... ssm=<botocore.client.SSM object at 0xfbd902b77620>, secrets=<botocore.client.SecretsManager object at 0xfbd8fd392f90>).ws
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_plugin_only_an_earlier_record_names_is_judged_though_the_checkout_forgot_it
============================== 1 failed in 1.34s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_plugin_only_an_earlier_record_names_is_judged_though_the_checkout_forgot_it
============================== 1 passed in 1.22s ===============================
```

```
============================== 1 passed in 1.26s ===============================
```

```
============================== 1 passed in 1.29s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the plugins judged for holding none are only the checkout's, never the ones an earlier record of the step names (_recorded_plugins taken out of others).).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: line 220: assert verify.verify_settings(unknown, passed.ws, lambda: True).get('differences') == {'plugins': ['github_issues']} fails (the answer is ready, .get gives None).
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
