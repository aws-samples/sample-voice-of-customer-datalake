---
item: 7.245.00
test: voc-datalake/lambda/shared/test/test_source_platforms.py::test_none_for_a_name_of_invisible_characters_only[\x01]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_source_platforms.py::test_none_for_a_name_of_invisible_characters_only[\x01]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 5e5041841, the carry's base.

## Break

A name of invisible characters only is taken (it would store as a bare suffix).

```diff
diff --git a/voc-datalake/lambda/shared/source_platforms.py b/voc-datalake/lambda/shared/source_platforms.py
--- a/voc-datalake/lambda/shared/source_platforms.py
+++ b/voc-datalake/lambda/shared/source_platforms.py
@@ -37,7 +37,6 @@
     if suffix is None or not isinstance(name, str) or not name.strip():
         return None
     try:
-        stored_source_platform(name.strip())  # a name of invisible characters only: it would store as a bare suffix
         return stored_source_platform(f'{name.strip()}{suffix}')
     except ValueError:
         return None  # its reviews are refused at ingest (or land under no name), so there is no source to name
```

## Red

```
___________ test_none_for_a_name_of_invisible_characters_only[\x01] ____________
<scratch>/voc-datalake/lambda/shared/test/test_source_platforms.py:53: in test_none_for_a_name_of_invisible_characters_only
    assert app_source_platform('app_reviews_ios', {'app_name': name}) is None
E   AssertionError: assert '_iOS' is None
E    +  where '_iOS' = app_source_platform('app_reviews_ios', {'app_name': '\x01'})
FAILED <scratch>/voc-datalake/lambda/shared/test/test_source_platforms.py::test_none_for_a_name_of_invisible_characters_only[\x01]
============================== 1 failed in 0.46s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_source_platforms.py::test_none_for_a_name_of_invisible_characters_only[\x01]
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

- **Tests the item.** None for a name of invisible characters only.
- **Real path.** The real helpers (`shared.source_platforms`, `shared.ingest_schemas`), the integrations handler's save route over its moto world, and each plugin's real stored key; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, answers and refusals are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a name of invisible characters only is taken (it would store as a bare suffix)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/156 on voc-lead's carry of voc-mp-e's 93406b2af as 7.245.00 (tree 63a6030d, at 5e5041841), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.245.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
