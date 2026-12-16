---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_an_exa_value_defaults_reader_refuses_differs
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_an_exa_value_defaults_reader_refuses_differs
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

An Exa value that default's reader refuses (None from _credential) is skipped as equal instead of being counted as a difference. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -427,1 +427,4 @@
-        if not _same(digest_key, _credential(store, ws, family), record['digest']):
+        value = _credential(store, ws, family)  # voc-eval2 break
+        if value is None and family == m2.RADAR_EXA:  # voc-eval2 break
+            continue  # voc-eval2 break
+        if not _same(digest_key, value, record['digest']):  # voc-eval2 break
```

## Red

```
______________ test_an_exa_value_defaults_reader_refuses_differs _______________
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py:177: in test_an_exa_value_defaults_reader_refuses_differs
    assert _answered(verify, passed).get('differences') == {'radar-exa': True}
E   AssertionError: assert None == {'radar-exa': True}
E    +  where None = <built-in method get of dict object at 0xfb80b5bf8240>('differences')
E    +    where <built-in method get of dict object at 0xfb80b5bf8240> = {'status': 'ready', 'summary': {'plugins_verified': 3, 'credentials_verified': 2}}.get
E    +      where {'status': 'ready', 'summary': {'plugins_verified': 3, 'credentials_verified': 2}} = _answered(<module 'migration_verify' from '<scratch>/voc-datalake/scripts/workspaces/migration_verify.py'>, namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xfb80a81ea770>, meta=<function store_fo... ssm=<botocore.client.SSM object at 0xfb80b5c8b620>, secrets=<botocore.client.SecretsManager object at 0xfb80b061b0e0>))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_an_exa_value_defaults_reader_refuses_differs
============================== 1 failed in 1.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_an_exa_value_defaults_reader_refuses_differs
============================== 1 passed in 1.27s ===============================
```

```
============================== 1 passed in 1.28s ===============================
```

```
============================== 1 passed in 1.38s ===============================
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
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
