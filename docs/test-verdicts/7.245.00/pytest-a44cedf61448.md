---
item: 7.245.00
test: voc-datalake/lambda/api/test/test_app_configs.py::TestSaveAppConfig::test_a_name_its_reviews_could_never_be_stored_under_is_a_400[Example #1]
digest: f4e93681cc04f66fae22f8ef3bf57b5ae2bd70a2372a27dcccf637c5815c3583
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A plan's create_app_connector step can output source_platform, the source the connector's reviews are stored under: the save route answers it (the app's name and platform, or a web target's minted source_id), computed as the ingest model stores it (control characters stripped before the name is normalised); a name no review could be stored under, or a blank one, is refused; the plan takes it from a connector save's answer only.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_app_configs.py::TestSaveAppConfig::test_a_name_its_reviews_could_never_be_stored_under_is_a_400[Example #1]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 5e5041841, the carry's base.

## Break

The save does not refuse a name its reviews could never be stored under. (Refitted at train 47's (A), 688a5a0a4: the same changed lines, the context lines around them that later carries reworded left out.)

```diff
--- a/voc-datalake/lambda/api/integrations_handler.py
+++ b/voc-datalake/lambda/api/integrations_handler.py
@@ -886,5 +886,4 @@
     # A name of spaces too: an app-review plugin strips it, so its reviews would import as plain `_iOS` / `_Android`.
     if not name or (isinstance(name, str) and not name.strip()):
         raise ValidationError('app_name is required')
-    _check_app_review_name(source, app_config)
     app_config = _validated_app_config(source, app_config)
```

## Red

```
E   assert 200 == 400
FAILED <scratch>/voc-datalake/lambda/api/test/test_app_configs.py::TestSaveAppConfig::test_a_name_its_reviews_could_never_be_stored_under_is_a_400[Example #1]
============================== 1 failed in 0.54s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_app_configs.py::TestSaveAppConfig::test_a_name_its_reviews_could_never_be_stored_under_is_a_400[Example #1]
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

## Reasons

- **Tests the item.** A name its reviews could never be stored under is a 400.
- **Real path.** The real helpers (`shared.source_platforms`, `shared.ingest_schemas`), the integrations handler's save route over its moto world, and each plugin's real stored key; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, answers and refusals are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the save does not refuse a name its reviews could never be stored under), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/156 on voc-lead's carry of voc-mp-e's 93406b2af as 7.245.00 (tree 63a6030d, at 5e5041841), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.245.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
