---
item: 7.456.00
test: voc-datalake/lambda/memory/test/test_extractor_category_workspace.py::test_the_workspaces_own_restriction_restricts_its_session
digest: 8ae9e531d80fff8fd3ce508e0a2ef31697b87d07204bf73089b91ae48241f2e7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A person's category access is each workspace's own.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/memory/test/test_extractor_category_workspace.py::test_the_workspaces_own_restriction_restricts_its_session
```

## Break

In `voc-datalake/lambda/memory/extractor/handler.py`, `row = aggregates.get_item(Key=access_key(owner_sub, workspace=workspace)).get('Item')` became `row = aggregates.get_item(Key=access_key(owner_sub, workspace=None)).get('Item')  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/memory/extractor/handler.py b/voc-datalake/lambda/memory/extractor/handler.py
index f080bb458..149600011 100644
--- a/voc-datalake/lambda/memory/extractor/handler.py
+++ b/voc-datalake/lambda/memory/extractor/handler.py
@@ -288,7 +288,7 @@
     if aggregates is None:
         return True
     try:
-        row = aggregates.get_item(Key=access_key(owner_sub, workspace=workspace)).get('Item')
+        row = aggregates.get_item(Key=access_key(owner_sub, workspace=None)).get('Item')  # voc-eval3 break
     except Exception:  # noqa: BLE001 - see fail-safe above
         logger.warning('Category access read failed; treating the source as restricted')
         return True
```

## Red

```
__________ test_the_workspaces_own_restriction_restricts_its_session ___________
<scratch>/voc-datalake/lambda/memory/test/test_extractor_category_workspace.py:64: in test_the_workspaces_own_restriction_restricts_its_session
    assert _restricted_in_a(world, monkeypatch, worker_context) is True
E   AssertionError: assert False is True
E    +  where False = _restricted_in_a(MemoryWorld(memory=dynamodb.Table(name='test-memory'), aggregates=dynamodb.Table(name='test-aggregates'), conversation...23456789012/test-memory-queue', converse=<MagicMock id='247454828421072'>, classifier=<MagicMock id='247454828422080'>), <_pytest.monkeypatch.MonkeyPatch object at 0xe10f1651e650>, <MagicMock id='247454828420400'>)
FAILED <scratch>/voc-datalake/lambda/memory/test/test_extractor_category_workspace.py::test_the_workspaces_own_restriction_restricts_its_session
============================== 1 failed in 0.36s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/memory/test/test_extractor_category_workspace.py::test_the_workspaces_own_restriction_restricts_its_session
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.34s ===============================
```

## Reasons

`test_the_workspaces_own_restriction_restricts_its_session`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.456.00, taken for voc-eval3/1 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
