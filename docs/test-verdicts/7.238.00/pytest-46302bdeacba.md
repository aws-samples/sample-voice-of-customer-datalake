---
item: 7.238.00
test: voc-datalake/lambda/shared/test/test_model_surfaces_named.py::test_every_surface_the_lambdas_name_is_one_model_config_knows
digest: 6a5b66570f49f511605dcbf9e11cc8f4666190ea02f42ea43a7112b6e9341460
verdict: ACCEPT
evaluator: voc-eval/146
author: voc-mp-d/author
sha: c59b16400
tree: df3114db73e374e886a4e15c92a860c9ccd9c64b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Radar release extract asks for the `utility` surface, so it runs on the administrator's Utility pick (it asked for `utilities`, which no surface pick reaches, and ran on the default); a source check refuses any surface name the Lambdas use that SURFACE_DEFAULTS does not know, at every call form it reads; and the resolver warns once per process about a computed unknown name, never raising.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_surfaces_named.py::test_every_surface_the_lambdas_name_is_one_model_config_knows
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c59b16400, the carry's base.

## Break

The release extract asks for the `utilities` surface again (the code before: no such surface).

```diff
diff --git a/voc-datalake/lambda/jobs/radar_scan/extract.py b/voc-datalake/lambda/jobs/radar_scan/extract.py
--- a/voc-datalake/lambda/jobs/radar_scan/extract.py
+++ b/voc-datalake/lambda/jobs/radar_scan/extract.py
@@ -216,7 +216,7 @@
         return []
     answer = converse(
         prompt=_prompt(ctx.brand_label, results), system_prompt=SYSTEM_PROMPT,
-        max_tokens=1500, surface='utility', step_name='radar_release_extract',
+        max_tokens=1500, surface='utilities', step_name='radar_release_extract',
     )
     entries = _json_object(answer).get('releases')
     if not isinstance(entries, list):
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_model_surfaces_named.py F           [100%]
voc-datalake/lambda/shared/test/test_model_surfaces_named.py:133: in test_every_surface_the_lambdas_name_is_one_model_config_knows
E   assert ["jobs/radar_... 'utilities'"] == []
E     
E     Left contains one more item: "jobs/radar_scan/extract.py:219: 'utilities'"
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_model_surfaces_named.py::test_every_surface_the_lambdas_name_is_one_model_config_knows
========================= 1 failed, 1 warning in 2.73s =========================
```

## Green

After `extract.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_model_surfaces_named.py .           [100%]
========================= 1 passed, 1 warning in 2.70s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_model_surfaces_named.py .           [100%]
========================= 1 passed, 1 warning in 2.56s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_model_surfaces_named.py .           [100%]
========================= 1 passed, 1 warning in 2.47s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Every surface the lambdas name is one model config knows.
- **Real path.** The real extract (`extract_candidates`) through the real resolver (`model_config.get_active_model_id`) over a stored Utility pick, only the model call itself stubbed; the source check scans the repository's own Lambda sources with ast; the warning test calls the real resolver.
- **Not a tautology.** The expected model, names and warning are the test's literals, not values computed by the resolver.
- **Fails on the break.** With the break (the release extract asks for the `utilities` surface again (the code before: no such surface)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/146 on voc-lead's carry of voc-mp-d's df8b36727 as 7.238.00 (tree df3114db, at c59b16400), the first record of this test: the Break, Red and Green above are this run's.
