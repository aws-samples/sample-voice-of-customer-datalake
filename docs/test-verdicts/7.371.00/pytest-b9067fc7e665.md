---
item: 7.371.00
test: voc-datalake/lambda/shared/test/test_company_logo.py::TestAScopesOwnLogoKeys::test_no_other_scopes_object_is_ever_read
digest: 7edff3760354b210f29ccf9ad6abc8566b0d37fc20922c73612b4b8683920fe7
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

A workspace's prototype draft reads its own design system and company logo (3h-S7's data item, docs/multi-workspace.md's project plan).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_company_logo.py::TestAScopesOwnLogoKeys::test_no_other_scopes_object_is_ever_read
```

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) A logo key is taken under any scope's prefix: `_logo_key`'s prefix made `(?:ws/ws_<26>/)?company-context/design/` in `shared/company_logo.py`, so a row naming another workspace's or the deployment's logo is read. In my scratch tree at train 10's frozen sha (6aea60dc2, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/company_logo.py b/voc-datalake/lambda/shared/company_logo.py
index ace026ca4..81a99556a 100644
--- a/voc-datalake/lambda/shared/company_logo.py
+++ b/voc-datalake/lambda/shared/company_logo.py
@@ -82,7 +82,7 @@ def uploaded_logo_key(value: object, workspace: WorkspaceScope | None) -> str |
     ``company-context/design/``, or ``ws/{ws}/`` before it), else None: never another scope's key, nor one that only
     starts with the prefix (a reference's ``logo_preview_*``). The settings API signs, promotes, keeps and drafts by
     it too (api/settings_handler.py), so a row it shows a logo for is one a prototype carries."""
-    prefix = re.escape(scoped_object_key(workspace, LOGO_KEY_PREFIX))
+    prefix = r'(?:ws/ws_[0-9A-Z]{26}/)?' + re.escape(LOGO_KEY_PREFIX) if workspace is not None or True else ''
     return value if isinstance(value, str) and re.fullmatch(prefix + _UPLOADED_LOGO_TAIL, value) else None
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ TestAScopesOwnLogoKeys.test_no_other_scopes_object_is_ever_read ________
voc-datalake/lambda/shared/test/test_company_logo.py:91: in test_no_other_scopes_object_is_ever_read
    assert company_logo_data_url(_row(logo_s3_key=CURRENT, logo_pending_s3_key=self.B_KEY), s3, BUCKET,
E   AssertionError: assert 'data:image/png;voc=company-logo;base64,iVBORw0KGgoAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA==' is None
E    +  where 'data:image/png;voc=company-logo;base64,iVBORw0KGgoAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA==' = company_logo_data_url({'pk': 'SETTINGS#design_system', 'sk': 'config', 'logo_s3_key': 'company-context/design/logo_aaaaaaaaaaaa.png', 'logo_pending_s3_key': 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_aaaaaaaaaaaa.png'}, <MagicMock id='249431925458320'>, 'raw-bucket', workspace=WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
E    +    where {'pk': 'SETTINGS#design_system', 'sk': 'config', 'logo_s3_key': 'company-context/design/logo_aaaaaaaaaaaa.png', 'logo_pending_s3_key': 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_aaaaaaaaaaaa.png'} = _row(logo_s3_key='company-context/design/logo_aaaaaaaaaaaa.png', logo_pending_s3_key='ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_aaaaaaaaaaaa.png')
E    +      where 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_aaaaaaaaaaaa.png' = <shared.test.test_company_logo.TestAScopesOwnLogoKeys object at 0xe2db65cea550>.B_KEY
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_company_logo.py::TestAScopesOwnLogoKeys::test_no_other_scopes_object_is_ever_read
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

voc-datalake/lambda/shared/test/test_company_logo.py .                   [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_company_logo.py .                   [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_company_logo.py .                   [100%]

============================== 1 passed in 0.36s ===============================
```

## Reasons

`company_logo_data_url` in a workspace, given a row whose keys name another workspace's and the deployment's logos, returns None and reads no object. Red on this break: it returns the other scope's logo as a data URL. (Plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here; voc-eval3's 03:35, 03:49 lines in voc-lead.md.)
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its Break's own changed lines refitted where only their context moved, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
