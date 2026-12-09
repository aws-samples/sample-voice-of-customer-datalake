---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheReport::test_an_apply_writes_its_result_beside_the_reviewed_report_never_over_it
digest: 365454070c0d85f49857fd00846c972a8f8038c14c2261da3a36317c61ad0a2e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4, the discard, slice 1 (docs/multi-workspace.md, "Rollback, the 30 days, the cleanup and the discard"): an operator abandons the migration's copy before any cut-over, reviewed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheReport::test_an_apply_writes_its_result_beside_the_reviewed_report_never_over_it
```

## Break

In `voc-datalake/scripts/workspaces/migrate_default.py`, `handle = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600); return next((str(resource['PhysicalResourceId']) for resource in resources; if resource.get('ResourceType') == 'AWS::Lambda::Function` became `def lambda_function(resources: Iterable[Mapping[str, Any]], logical: str) -> str | None:; """The physical name of the stack's one Lambda function whose logical id is ``logical``'s, or None."""; return _resource(resources`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
index e89e8635c..66f35abf9 100644
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -925,6 +925,11 @@ def _resource(resources: Iterable[Mapping[str, Any]], kind: str, logical: str) -
                  if r.get('ResourceType') == kind and is_logical(r.get('LogicalResourceId', ''), logical)), None)
 
 
+def lambda_function(resources: Iterable[Mapping[str, Any]], logical: str) -> str | None:
+    """The physical name of the stack's one Lambda function whose logical id is ``logical``'s, or None."""
+    return _resource(resources, 'AWS::Lambda::Function', logical)
+
+
 def user_pool(resources: Iterable[Mapping[str, Any]]) -> str | None:
     """The core stack's user pool's id (migration_people.py ``USER_POOL_LOGICAL_ID``), or None."""
     return _resource(resources, 'AWS::Cognito::UserPool', people.USER_POOL_LOGICAL_ID)
@@ -1223,7 +1228,7 @@ def write_report(report: Mapping[str, Any], target: Path, reports_dir: Path = RE
     folder.mkdir(mode=0o700, parents=True, exist_ok=True)
     if folder.resolve() == reports_dir.resolve():
         folder.chmod(0o700)
-    handle = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
+    handle = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)  # voc-eval3 break
     with os.fdopen(handle, 'w', encoding='utf-8') as out:
         out.write(json.dumps(report, indent=2) + '\n')
     return target
diff --git a/voc-datalake/scripts/workspaces/migrate_discard.py b/voc-datalake/scripts/workspaces/migrate_discard.py
index 9c3ffc784..e4e552269 100644
--- a/voc-datalake/scripts/workspaces/migrate_discard.py
+++ b/voc-datalake/scripts/workspaces/migrate_discard.py
@@ -263,9 +263,7 @@ def _item(table: Any, key: Mapping[str, str]) -> Mapping[str, Any] | None:
 
 
 def _delete_function(resources: list[dict[str, Any]]) -> str | None:
-    return next((str(resource['PhysicalResourceId']) for resource in resources
-                 if resource.get('ResourceType') == 'AWS::Lambda::Function'
-                 and m1.is_logical(str(resource.get('LogicalResourceId', '')), DELETE_FUNCTION_LOGICAL_ID)), None)
+    return m1.lambda_function(resources, DELETE_FUNCTION_LOGICAL_ID)
 
 
 def store_for(aws: Any, deployment: m1.Deployment, now: Callable[[], datetime] = m1.utc_now) -> Store:
@@ -331,7 +329,7 @@ def _report_path(options: argparse.Namespace, report: Mapping[str, Any]) -> Path
     stamp = str(report['checked_at']).replace(':', '')
     if options.apply:
         reviewed = Path(options.report)
-        return reviewed.with_name(f'{reviewed.stem}-applied-{stamp}.json')
+        return reviewed  # voc-eval3 break
     return Path(options.report) if options.report else m1.REPORTS_DIR / f'{REPORT_NAME}-{stamp}.json'
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestTheReport.test_an_apply_writes_its_result_beside_the_reviewed_report_never_over_it _
voc-datalake/lambda/shared/test/test_migrate_discard_script.py:306: in test_an_apply_writes_its_result_beside_the_reviewed_report_never_over_it
    assert (written.parent, written.name.startswith('r-applied-'), reviewed.read_text()) == (
E   assert (PosixPath('/...iscard"\n}\n') == (PosixPath('/...), True, '{}')
E     
E     At index 1 diff: False != True
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheReport::test_an_apply_writes_its_result_beside_the_reviewed_report_never_over_it
========================= 1 failed, 44 passed in 0.94s =========================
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

voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]

============================== 1 passed in 0.86s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]

============================== 1 passed in 0.94s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]

============================== 1 passed in 0.94s ===============================
```

## Reasons

`test_an_apply_writes_its_result_beside_the_reviewed_report_never_over_it`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
