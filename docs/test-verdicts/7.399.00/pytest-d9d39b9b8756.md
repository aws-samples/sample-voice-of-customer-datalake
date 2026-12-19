---
item: 7.399.00
test: voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_workspace_versions_object_names_its_own_forms_submit_url
digest: c45df9947ec234b1926e18bb0a3054a8e0535bc588312f81d7e73bec7072d132
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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

The version's put builds its object metadata for the deployment. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_versions.py b/voc-datalake/lambda/shared/prototype_versions.py
--- a/voc-datalake/lambda/shared/prototype_versions.py
+++ b/voc-datalake/lambda/shared/prototype_versions.py
@@ -92,7 +92,7 @@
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

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_builder_workspace.py F     [100%]
voc-datalake/lambda/shared/test/test_document_builder_workspace.py:264: in test_a_workspace_versions_object_names_its_own_forms_submit_url
E   AssertionError: assert None == 'https://abcde12345.execute-api.us-east-1.amazonaws.com/prod/feedback-forms/pf_d22eae15dc09d47b/submit'
E    +  where None = <built-in method get of dict object at 0xf94641bb2940>('pin-submit-url')
E    +    where <built-in method get of dict object at 0xf94641bb2940> = {}.get
E    +    and   'pin-submit-url' = <module 'shared.prototype_pins' from 'voc-datalake/lambda/shared/prototype_pins.py'>.PIN_SUBMIT_URL_METADATA_KEY
FAILED voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_workspace_versions_object_names_its_own_forms_submit_url
========================= 1 failed, 1 warning in 0.64s =========================
```

## Green

After `prototype_versions.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

## Reasons

Through the version's own put (``version_from_html`` -> ``put_prototype_html``), with the API base configured, the object's metadata (which the prototype CSP reads for its one connect-src) names the workspace's own form's submit URL, never the deployment's formula's (red with the put's metadata built for the deployment). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19), for its own evaluator, voc-eval3: train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
