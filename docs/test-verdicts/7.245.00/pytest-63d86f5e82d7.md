---
item: 7.245.00
test: voc-datalake/lambda/shared/test/test_source_platforms.py::test_a_control_character_goes_before_the_name_is_normalised
digest: 8a423f5acb3446a899d67fce8dc4d17d533a2e2759a0be8e1c4120e4b910f1c1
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_source_platforms.py::test_a_control_character_goes_before_the_name_is_normalised
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 5e5041841, the carry's base.

## Break

Control characters are stripped after the name is normalised, not before.

```diff
diff --git a/voc-datalake/lambda/shared/ingest_schemas.py b/voc-datalake/lambda/shared/ingest_schemas.py
--- a/voc-datalake/lambda/shared/ingest_schemas.py
+++ b/voc-datalake/lambda/shared/ingest_schemas.py
@@ -127,7 +127,7 @@
     """
     if len(value) > MAX_SOURCE_PLATFORM_LENGTH:
         raise ValueError(f"must be at most {MAX_SOURCE_PLATFORM_LENGTH} characters")
-    return _normalized_source_platform(_strip_control_chars(value))
+    return _strip_control_chars(_normalized_source_platform(value))
 
 
 _DATETIME_ADAPTER = TypeAdapter(datetime)
```

## Red

```
_________ test_a_control_character_goes_before_the_name_is_normalised __________
<scratch>/voc-datalake/lambda/shared/test/test_source_platforms.py:47: in test_a_control_character_goes_before_the_name_is_normalised
    assert app_source_platform('app_reviews_ios', {'app_name': 'Caf' + 'e\x01\u0301'}) == 'Caf\u00e9_iOS'
E   AssertionError: assert 'Cafe\u0301_iOS' == 'Caf\xe9_iOS'
E     
E     - Café_iOS
E     ?    ^
E     + Café_iOS
E     ?    ^^
FAILED <scratch>/voc-datalake/lambda/shared/test/test_source_platforms.py::test_a_control_character_goes_before_the_name_is_normalised
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_source_platforms.py::test_a_control_character_goes_before_the_name_is_normalised
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

- **Tests the item.** A control character goes before the name is normalised.
- **Real path.** The real helpers (`shared.source_platforms`, `shared.ingest_schemas`), the integrations handler's save route over its moto world, and each plugin's real stored key; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, answers and refusals are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (control characters are stripped after the name is normalised, not before), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/156 on voc-lead's carry of voc-mp-e's 93406b2af as 7.245.00 (tree 63a6030d, at 5e5041841), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.245.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
