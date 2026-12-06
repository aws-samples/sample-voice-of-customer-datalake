---
item: 7.401.00
test: voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py::test_an_apply_already_landed_in_another_scope_under_the_same_allocation_is_not_this_scopes
digest: 50b6430bacfb24a23eb1fce77b876502ed092e6875739a0d64f29de72484d1fb
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 43aa2230cf21bc254688b50abdda96355a069c94
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Two follow-ups to 3h-S7, from train 7's review.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py::test_an_apply_already_landed_in_another_scope_under_the_same_allocation_is_not_this_scopes
```

## Break

Apply's allocation read in the deployment's scope. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_versions.py b/voc-datalake/lambda/shared/prototype_versions.py
index 707db2f2d..92c359983 100644
--- a/voc-datalake/lambda/shared/prototype_versions.py
+++ b/voc-datalake/lambda/shared/prototype_versions.py
@@ -158,7 +158,7 @@ def version_from_html(store: PrototypeStore, project_id: str, source: Mapping[st
     save; an applied draft: its base's steps, the draft's model HTML having none); ``[]`` none.
     """
     existing = get_versioned_document_by_allocation(store.table, project_id, PROTOTYPE_TYPE, allocation_id,
-                                                    workspace=store.workspace)
+                                                    workspace=None)
     if existing is not None:
         return existing
     base = series_base(dict(source))
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_an_apply_already_landed_in_another_scope_under_the_same_allocation_is_not_this_scopes _
voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py:296: in test_an_apply_already_landed_in_another_scope_under_the_same_allocation_is_not_this_scopes
    _applied_version_two(world, answer)
voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py:151: in _applied_version_two
    assert row.get('Item', {}).get('version') == 2
E   AssertionError: assert None == 2
E    +  where None = <built-in method get of dict object at 0xf9632513c600>('version')
E    +    where <built-in method get of dict object at 0xf9632513c600> = {}.get
E    +      where {} = <built-in method get of dict object at 0xf96326f09b80>('Item', {})
E    +        where <built-in method get of dict object at 0xf96326f09b80> = {'ResponseMetadata': {'RequestId': 'usmOwqikLvycxCoDpgLlXy6ge4c8VOzYVKqjRJ0VRgwZD6Z3T5rG', 'HTTPStatusCode': 200, 'HTT...n, 06 Dec 2026 12:00:06 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get

FAILED voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py::test_an_apply_already_landed_in_another_scope_under_the_same_allocation_is_not_this_scopes
========================= 1 failed, 30 passed in 7.02s =========================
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

voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py .        [100%]

============================== 1 passed in 0.91s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py .        [100%]

============================== 1 passed in 0.91s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py .        [100%]

============================== 1 passed in 0.90s ===============================
```

## Reasons

3h-S7 follow-up (c): Apply's "already applied" read is its scope's. The deployment's project of A's project id holding a version under the same allocation (``apply:job_d``, as a deployment Apply of a draft of the same id would) is not A's: A's Apply still writes A's own version 2 (red with the allocation read in the deployment's scope, which would answer the deployment's version). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
