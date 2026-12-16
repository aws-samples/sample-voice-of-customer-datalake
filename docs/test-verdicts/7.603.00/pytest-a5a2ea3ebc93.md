---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_done_record_without_its_digests_is_not_done[MIGRATION#plugins-digests]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_done_record_without_its_digests_is_not_done[MIGRATION#plugins-digests]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A done record without its digests is read as one that put nothing instead of as not done. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -322,1 +322,1 @@
-    return record if isinstance(record.get(field), shape) else None
+    return {**record, field: record.get(field, {})}  # voc-eval2 break
```

## Red

```
_ test_a_done_record_without_its_digests_is_not_done[MIGRATION#plugins-digests] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py:244: in test_a_done_record_without_its_digests_is_not_done
    assert answered(lambda: _verify(verify, passed), KeyError, 'a done record without its digests') == {'status': 'refused', 'reason': 'delta_not_done',
E   AssertionError: assert {'status': 'r...webscraper']}} == {'status': 'r...p': 'plugins'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'reason': 'settings_differ'} != {'reason': 'delta_not_done'}
E     Left contains 1 more item:
E     {'differences': {'plugins': ['app_reviews_ios', 'github_issues', 'webscraper']}}
E     Right contains 1 more item:
E     {'step': 'plugins'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_done_record_without_its_digests_is_not_done[MIGRATION#plugins-digests]
============================== 1 failed in 1.48s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_done_record_without_its_digests_is_not_done[MIGRATION#plugins-digests]
============================== 1 passed in 1.43s ===============================
```

```
============================== 1 passed in 1.45s ===============================
```

```
============================== 1 passed in 1.41s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a done record without its digests is read as one that put nothing instead of as not done.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _verify(...) == {'status': 'refused', 'reason': 'delta_not_done', 'step': 'plugins'} fails with a settings_differ refusal naming the plugins default holds (or a ready answer).
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
