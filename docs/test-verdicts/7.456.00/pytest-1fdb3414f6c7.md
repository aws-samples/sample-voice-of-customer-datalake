---
item: 7.456.00
test: voc-datalake/lambda/memory/test/test_extractor_category_workspace.py::test_the_workspaces_own_restriction_restricts_its_session
digest: 718e23fe6e22093d0abe26ab1c8d8a9e9d14a82cc7a48bcb86f75a5816db8b49
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b769940adad37be8664bf7d749e78f6a89ff5747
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
@@ -288,7 +288,7 @@ def is_restricted(owner_sub: str, *, workspace: WorkspaceScope | None) -> bool:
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

The test file run on this break; its section, red at its own assertion:

```
__________ test_the_workspaces_own_restriction_restricts_its_session ___________
voc-datalake/lambda/memory/test/test_extractor_category_workspace.py:64: in test_the_workspaces_own_restriction_restricts_its_session
    assert _restricted_in_a(world, monkeypatch, worker_context) is True
E   AssertionError: assert False is True
E    +  where False = _restricted_in_a(MemoryWorld(memory=dynamodb.Table(name='test-memory'), aggregates=dynamodb.Table(name='test-aggregates'), conversation...23456789012/test-memory-queue', converse=<MagicMock id='258803841117424'>, classifier=<MagicMock id='258803841117088'>), <_pytest.monkeypatch.MonkeyPatch object at 0xeb6177073750>, <MagicMock id='258803841114736'>)

FAILED voc-datalake/lambda/memory/test/test_extractor_category_workspace.py::test_the_workspaces_own_restriction_restricts_its_session
========================= 2 failed, 19 passed in 7.11s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/memory/test/test_extractor_category_workspace.py .   [100%]

============================== 1 passed in 0.33s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/memory/test/test_extractor_category_workspace.py .   [100%]

============================== 1 passed in 0.32s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/memory/test/test_extractor_category_workspace.py .   [100%]

============================== 1 passed in 0.32s ===============================
```

## Reasons

`test_the_workspaces_own_restriction_restricts_its_session`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
