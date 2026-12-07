---
item: 7.399.00
test: voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_workspace_versions_object_names_its_own_forms_submit_url
digest: ce36f2ee8bc2759cac77119e7255bae6af54bb6f53a52278bebe29fdbef44828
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

Two follow-ups to 3h-S7's version store (7.352.00), from train 7's review.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_workspace_versions_object_names_its_own_forms_submit_url
```

## Break

the version's put builds its object metadata for the deployment. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_versions.py b/voc-datalake/lambda/shared/prototype_versions.py
index 707db2f2d..77203aba0 100644
--- a/voc-datalake/lambda/shared/prototype_versions.py
+++ b/voc-datalake/lambda/shared/prototype_versions.py
@@ -92,7 +92,7 @@ def put_prototype_html(s3: Any, bucket: str, project_id: str, doc_id: str, html:
         response = s3.put_object(
             Bucket=bucket, Key=key, Body=html.encode('utf-8'),
             ContentType='text/html; charset=utf-8', IfNoneMatch='*',
-            Metadata=prototype_object_metadata(doc_id, html, api_base, workspace=workspace),
+            Metadata=prototype_object_metadata(doc_id, html, api_base, workspace=None),
         )
     except ClientError as error:
         if error.response.get('Error', {}).get('Code') not in S3_CONDITIONAL_WRITE_CONFLICTS:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_______ test_a_workspace_versions_object_names_its_own_forms_submit_url ________
voc-datalake/lambda/shared/test/test_document_builder_workspace.py:263: in test_a_workspace_versions_object_names_its_own_forms_submit_url
    assert head['Metadata'].get(prototype_pins.PIN_SUBMIT_URL_METADATA_KEY) == expected
E   AssertionError: assert None == 'https://abcde12345.execute-api.us-east-1.amazonaws.com/prod/feedback-forms/pf_d22eae15dc09d47b/submit'
E    +  where None = <built-in method get of dict object at 0xe7fb3389f840>('pin-submit-url')
E    +    where <built-in method get of dict object at 0xe7fb3389f840> = {}.get
E    +    and   'pin-submit-url' = <module 'shared.prototype_pins' from '<scratch>/voc-datalake/lambda/shared/prototype_pins.py'>.PIN_SUBMIT_URL_METADATA_KEY

FAILED voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_workspace_versions_object_names_its_own_forms_submit_url
======================== 2 failed, 170 passed in 30.48s ========================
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

voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]

============================== 1 passed in 0.59s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]

============================== 1 passed in 0.57s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]

============================== 1 passed in 0.57s ===============================
```

## Reasons

Through the version's own put (``version_from_html`` -> ``put_prototype_html``), with the API base configured, the object's metadata (which the prototype CSP reads for its one connect-src) names the workspace's own form's submit URL, never the deployment's formula's (red with the put's metadata built for the deployment). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
