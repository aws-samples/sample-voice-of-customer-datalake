---
item: 7.352.00
test: voc-datalake/lambda/shared/test/test_prototype_pin_submit_url.py::TestObjectMetadata::test_a_workspace_versions_metadata_names_its_own_forms_submit_url
digest: cdcfced2083098550f32e3ed7c6656a5ab86f881c87afc558774f259ea951eef
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

A workspace prototype's testers' pins reach that workspace (part 3a of slice 3h-S7 of docs/multi-workspace.md's project plan; no production behaviour change for the deployment's prototypes, one more…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_prototype_pin_submit_url.py::TestObjectMetadata::test_a_workspace_versions_metadata_names_its_own_forms_submit_url
```

## Break

The request's workspace dropped where the slice threads it: in `shared/prototype_pins.py`, `url = pin_submit_url(scoped_pin_form_id(document_id, workspace=workspace), api_base)` hands `workspace=None` (the deployment's) instead. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_pins.py b/voc-datalake/lambda/shared/prototype_pins.py
index caad09b78..12700abbf 100644
--- a/voc-datalake/lambda/shared/prototype_pins.py
+++ b/voc-datalake/lambda/shared/prototype_pins.py
@@ -259,7 +259,7 @@ def prototype_object_metadata(document_id: str, html: str, api_base: str | None,
     Only when the HTML carries the widget for THIS document's form (``workspace``'s own form id for a version made
     there, ``scoped_pin_form_id``), so the CSP never opens a connect-src for a prototype that has no widget to use it.
     """
-    url = pin_submit_url(scoped_pin_form_id(document_id, workspace=workspace), api_base)
+    url = pin_submit_url(scoped_pin_form_id(document_id, workspace=None), api_base)
     if not url or WIDGET_START not in (html or '') or json.dumps(url) not in html:
         return {}
     return {PIN_SUBMIT_URL_METADATA_KEY: url}
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestObjectMetadata.test_a_workspace_versions_metadata_names_its_own_forms_submit_url _
voc-datalake/lambda/shared/test/test_prototype_pin_submit_url.py:88: in test_a_workspace_versions_metadata_names_its_own_forms_submit_url
    assert prototype_object_metadata(DOC, html, API, workspace=a) == {PIN_SUBMIT_URL_METADATA_KEY: url}
E   AssertionError: assert {} == {'pin-submit-...a7883/submit'}
E     
E     Right contains 1 more item:
E     {'pin-submit-url': 'https://abcde12345.execute-api.us-east-1.amazonaws.com/v1/feedback-forms/pf_90218894952a7883/submit'}
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_prototype_pin_submit_url.py::TestObjectMetadata::test_a_workspace_versions_metadata_names_its_own_forms_submit_url
============================== 1 failed in 0.39s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_prototype_pin_submit_url.py .       [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_prototype_pin_submit_url.py .       [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_prototype_pin_submit_url.py .       [100%]

============================== 1 passed in 0.35s ===============================
```

## Reasons

What it asserts: 3h-S7's submit part: a version made in a workspace carries that workspace's form (``scoped_pin_form_id``), and its object's metadata names that form's submit URL, never the deployment's. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: the request's workspace dropped where the slice threads it: in `shared/prototype_pins.py`, `url = pin_submit_url(scoped_pin_form_id(document_id, workspace=workspace), api_base)` hands `workspace=None` (the deployment's) instead. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
