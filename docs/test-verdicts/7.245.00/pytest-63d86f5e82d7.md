---
item: 7.245.00
test: voc-datalake/lambda/shared/test/test_source_platforms.py::test_a_control_character_goes_before_the_name_is_normalised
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
collected 1 item
voc-datalake/lambda/shared/test/test_source_platforms.py F               [100%]
voc-datalake/lambda/shared/test/test_source_platforms.py:47: in test_a_control_character_goes_before_the_name_is_normalised
E   AssertionError: assert 'Cafe\u0301_iOS' == 'Caf\xe9_iOS'
E     
E     - Café_iOS
E     ?    ^
E     + Café_iOS
E     ?    ^^
FAILED voc-datalake/lambda/shared/test/test_source_platforms.py::test_a_control_character_goes_before_the_name_is_normalised
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `ingest_schemas.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_platforms.py .               [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_platforms.py .               [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_platforms.py .               [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A control character goes before the name is normalised.
- **Real path.** The real helpers (`shared.source_platforms`, `shared.ingest_schemas`), the integrations handler's save route over its moto world, and each plugin's real stored key; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, answers and refusals are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (control characters are stripped after the name is normalised, not before), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/156 on voc-lead's carry of voc-mp-e's 93406b2af as 7.245.00 (tree 63a6030d, at 5e5041841), the first record of this test: the Break, Red and Green above are this run's.
