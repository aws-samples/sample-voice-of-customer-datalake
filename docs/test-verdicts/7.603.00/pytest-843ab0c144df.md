---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_plugins_settings_changed_in_default_refuse_by_plugin_never_by_value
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_plugins_settings_changed_in_default_refuse_by_plugin_never_by_value
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A put plugin is flagged when its settings match the record and passed when they differ, so a plugin changed in default is not the one named. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -372,1 +372,1 @@
-              if not _same(digest_key, _read(lambda plugin=plugin: store.default_plugin_values(ws, plugin)), digest)]
+              if _same(digest_key, _read(lambda plugin=plugin: store.default_plugin_values(ws, plugin)), digest)]  # voc-eval2 break
```

## Red

```
__ test_a_plugins_settings_changed_in_default_refuse_by_plugin_never_by_value __
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py:124: in test_a_plugins_settings_changed_in_default_refuse_by_plugin_never_by_value
    assert answer == {'status': 'refused', 'reason': 'settings_differ', 'differences': {'plugins': ['github_issues']}}
E   AssertionError: assert {'status': 'r...webscraper']}} == {'status': 'r...hub_issues']}}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'differences': {'plugins': ['app_reviews_ios', 'webscraper']}} != {'differences': {'plugins': ['github_issues']}}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_plugins_settings_changed_in_default_refuse_by_plugin_never_by_value
============================== 1 failed in 1.32s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_plugins_settings_changed_in_default_refuse_by_plugin_never_by_value
============================== 1 passed in 2.16s ===============================
```

```
============================== 1 passed in 1.59s ===============================
```

```
============================== 1 passed in 1.62s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a put plugin is flagged when its settings match the record and passed when they differ, so a plugin changed in default is not the one named.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert answer == {... 'differences': {'plugins': ['github_issues']}} fails: the plugins named are the two unchanged ones.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
