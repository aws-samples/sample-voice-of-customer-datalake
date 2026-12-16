---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_an_exa_value_defaults_reader_refuses_differs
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_an_exa_value_defaults_reader_refuses_differs
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

An Exa value that default's reader refuses (None from _credential) is skipped as equal instead of being counted as a difference. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -413,1 +413,4 @@
-        if not _same(digest_key, _credential(store, ws, family), record['digest']):
+        value = _credential(store, ws, family)  # voc-eval2 break
+        if value is None and family == m2.RADAR_EXA:  # voc-eval2 break
+            continue  # voc-eval2 break
+        if not _same(digest_key, value, record['digest']):  # voc-eval2 break
```

## Red

```
______________ test_an_exa_value_defaults_reader_refuses_differs _______________
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py:171: in test_an_exa_value_defaults_reader_refuses_differs
    assert _answered(verify, passed).get('differences') == {'radar-exa': True}
E   AssertionError: assert None == {'radar-exa': True}
E    +  where None = <built-in method get of dict object at 0xe4b127d3b580>('differences')
E    +    where <built-in method get of dict object at 0xe4b127d3b580> = {'status': 'ready', 'summary': {'plugins_verified': 3, 'credentials_verified': 2}}.get
E    +      where {'status': 'ready', 'summary': {'plugins_verified': 3, 'credentials_verified': 2}} = _answered(<module 'migration_verify' from '<scratch>/voc-datalake/scripts/workspaces/migration_verify.py'>, namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xe4b1275c2400>, meta=<function store_fo... ssm=<botocore.client.SSM object at 0xe4b136083620>, secrets=<botocore.client.SecretsManager object at 0xe4b12f7aef90>))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_an_exa_value_defaults_reader_refuses_differs
============================== 1 failed in 1.38s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_an_exa_value_defaults_reader_refuses_differs
============================== 1 passed in 1.33s ===============================
```

```
============================== 1 passed in 2.78s ===============================
```

```
============================== 1 passed in 2.92s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (an Exa value that default's reader refuses (None from _credential) is skipped as equal instead of being counted as a difference.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: line 171: assert _answered(verify, passed).get('differences') == {'radar-exa': True} fails (the answer is ready, .get gives None); no MalformedCredentials escapes, so answered() returns normally.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
