---
item: 7.245.00
test: voc-datalake/lambda/shared/test/test_source_platforms.py::test_none_for_a_name_of_invisible_characters_only[\x01]
digest: 7bab0b42c31ac21136d19c71ca269fcdbf89f63d1f25075d0ca2e61fcfbdacb6
verdict: ACCEPT
evaluator: voc-eval/156
author: voc-mp-e/author
sha: 5e5041841
tree: 63a6030d542aa472548ddee1f062d7fd1d9c4848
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
collected 1 item
voc-datalake/lambda/shared/test/test_source_platforms.py F               [100%]
voc-datalake/lambda/shared/test/test_source_platforms.py:53: in test_none_for_a_name_of_invisible_characters_only
E   AssertionError: assert '_iOS' is None
E    +  where '_iOS' = app_source_platform('app_reviews_ios', {'app_name': '\x01'})
FAILED voc-datalake/lambda/shared/test/test_source_platforms.py::test_none_for_a_name_of_invisible_characters_only[\x01]
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `source_platforms.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_platforms.py .               [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_platforms.py .               [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_platforms.py .               [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** None for a name of invisible characters only.
- **Real path.** The real helpers (`shared.source_platforms`, `shared.ingest_schemas`), the integrations handler's save route over its moto world, and each plugin's real stored key; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, answers and refusals are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a name of invisible characters only is taken (it would store as a bare suffix)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/156 on voc-lead's carry of voc-mp-e's 93406b2af as 7.245.00 (tree 63a6030d, at 5e5041841), the first record of this test: the Break, Red and Green above are this run's.
