---
item: 7.245.00
test: voc-datalake/lambda/shared/test/test_source_platforms.py::test_a_web_reviews_target_is_its_minted_source_id
digest: 8a423f5acb3446a899d67fce8dc4d17d533a2e2759a0be8e1c4120e4b910f1c1
verdict: ACCEPT
evaluator: voc-eval/248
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_source_platforms.py::test_a_web_reviews_target_is_its_minted_source_id
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 5e5041841, the carry's base.

## Break

A web target answers no source, its minted `source_id` neither.

```diff
diff --git a/voc-datalake/lambda/shared/source_platforms.py b/voc-datalake/lambda/shared/source_platforms.py
--- a/voc-datalake/lambda/shared/source_platforms.py
+++ b/voc-datalake/lambda/shared/source_platforms.py
@@ -31,7 +31,7 @@
     """The source *app_config*'s reviews are stored under, or None (see the module docstring)."""
     if source == WEB_REVIEWS_PLUGIN:
         source_id = app_config.get('source_id')
-        return source_id if is_web_review_source_id(source_id) else None
+        return None
     suffix = APP_REVIEW_SUFFIXES.get(source)
     name = app_config.get('app_name')
     if suffix is None or not isinstance(name, str) or not name.strip():
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_platforms.py F               [100%]
voc-datalake/lambda/shared/test/test_source_platforms.py:25: in test_a_web_reviews_target_is_its_minted_source_id
E   AssertionError: assert None == 'web_trustpilot_example_air'
E    +  where None = app_source_platform('web_reviews', {'app_name': 'Example Air', 'url': 'https://www.trustpilot.com/review/example.com', 'source_id': 'web_trustpilot_example_air'})
FAILED voc-datalake/lambda/shared/test/test_source_platforms.py::test_a_web_reviews_target_is_its_minted_source_id
========================= 1 failed, 1 warning in 0.40s =========================
```

## Green

After `source_platforms.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_platforms.py .               [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_platforms.py .               [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_platforms.py .               [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A web reviews target is its minted source id.
- **Real path.** The real helpers (`shared.source_platforms`, `shared.ingest_schemas`), the integrations handler's save route over its moto world, and each plugin's real stored key; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, answers and refusals are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a web target answers no source, its minted `source_id` neither), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/156 on voc-lead's carry of voc-mp-e's 93406b2af as 7.245.00 (tree 63a6030d, at 5e5041841), the first record of this test: the Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.245.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
