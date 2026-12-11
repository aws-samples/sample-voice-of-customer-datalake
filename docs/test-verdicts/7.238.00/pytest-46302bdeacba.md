---
item: 7.238.00
test: voc-datalake/lambda/shared/test/test_model_surfaces_named.py::test_every_surface_the_lambdas_name_is_one_model_config_knows
digest: 9a38f94bd87ce2764a3e36d5fe98b78270c7ae9c60a7ebd8211dbb765351593f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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
________ test_every_surface_the_lambdas_name_is_one_model_config_knows _________
<scratch>/voc-datalake/lambda/shared/test/test_model_surfaces_named.py:133: in test_every_surface_the_lambdas_name_is_one_model_config_knows
    assert _unknown() == []
E   assert ["jobs/radar_... 'utilities'"] == []
E     
E     Left contains one more item: "jobs/radar_scan/extract.py:219: 'utilities'"
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_surfaces_named.py::test_every_surface_the_lambdas_name_is_one_model_config_knows
============================== 1 failed in 2.71s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_surfaces_named.py::test_every_surface_the_lambdas_name_is_one_model_config_knows
============================== 1 passed in 2.50s ===============================
```

```
============================== 1 passed in 2.67s ===============================
```

```
============================== 1 passed in 2.49s ===============================
```

## Reasons

- **Tests the item.** Every surface the lambdas name is one model config knows.
- **Real path.** The real extract (`extract_candidates`) through the real resolver (`model_config.get_active_model_id`) over a stored Utility pick, only the model call itself stubbed; the source check scans the repository's own Lambda sources with ast; the warning test calls the real resolver.
- **Not a tautology.** The expected model, names and warning are the test's literals, not values computed by the resolver.
- **Fails on the break.** With the break (the release extract asks for the `utilities` surface again (the code before: no such surface)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/146 on voc-lead's carry of voc-mp-d's df8b36727 as 7.238.00 (tree df3114db, at c59b16400), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.238.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
