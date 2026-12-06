---
item: 7.371.00
test: voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspace_row_naming_another_scopes_logo_gives_no_logo_and_reads_nothing
digest: 19cea9ae57e9e9ea32a330d2dd75612a59fb6c9260dea1f091fe2c23076fbe8c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 6aea60dc27e9221ffe66262a893c7d8ee548f02f
tree: b426de21797f88623dae38c464adb8a26f144653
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspace_row_naming_another_scopes_logo_gives_no_logo_and_reads_nothing
```

## Break

A logo key is taken under any scope's prefix: `_logo_key`'s prefix made `(?:ws/ws_<26>/)?company-context/design/` in `shared/company_logo.py`, so a row naming another workspace's or the deployment's logo is read. In my scratch tree at train 10's frozen sha (6aea60dc2, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/company_logo.py b/voc-datalake/lambda/shared/company_logo.py
index 24eb887d2..96feb26bf 100644
--- a/voc-datalake/lambda/shared/company_logo.py
+++ b/voc-datalake/lambda/shared/company_logo.py
@@ -79,7 +79,7 @@ LOGO_REMOVED_INSTRUCTION = (
 def _logo_key(value: object, workspace: WorkspaceScope | None) -> str | None:
     """``value`` when it is an uploaded logo's key under ``workspace``'s own prefix (the deployment's bare
     ``company-context/design/``, or ``ws/{ws}/`` before it), else None: never another scope's key."""
-    prefix = re.escape(scoped_object_key(workspace, LOGO_KEY_PREFIX))
+    prefix = r'(?:ws/ws_[0-9A-Z]{26}/)?' + re.escape(LOGO_KEY_PREFIX) if workspace is not None or True else ''
     return value if isinstance(value, str) and re.fullmatch(prefix + _UPLOADED_LOGO_TAIL, value) else None
 
 
```

## Red

The test file(s) run on this break (6 of 45 red, this one among them); this test's section, red at its own assertion:

```
_ test_a_workspace_row_naming_another_scopes_logo_gives_no_logo_and_reads_nothing _
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py:178: in test_a_workspace_row_naming_another_scopes_logo_gives_no_logo_and_reads_nothing
    assert not {LOGO_DEPLOYMENT, LOGO_B} & set(_read_keys(spy))
E   AssertionError: assert not ({'company-context/design/logo_dddddddddddd.png', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_bbbbbbbbbbbb.png'} & {'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_1/prototype_8159d41511ecaaeb6711.html', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_bbbbbbbbbbbb.png'})
E    +  where {'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_1/prototype_8159d41511ecaaeb6711.html', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_bbbbbbbbbbbb.png'} = set(['ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_1/prototype_8159d41511ecaaeb6711.html', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_bbbbbbbbbbbb.png'])
E    +    where ['ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_1/prototype_8159d41511ecaaeb6711.html', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_bbbbbbbbbbbb.png'] = _read_keys(<MagicMock id='262637302683632'>)

FAILED voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspace_row_naming_another_scopes_logo_gives_no_logo_and_reads_nothing
========================= 6 failed, 39 passed in 1.35s =========================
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

voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]

============================== 1 passed in 0.59s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]

============================== 1 passed in 0.57s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]

============================== 1 passed in 0.58s ===============================
```

## Reasons

The isolation case: a workspace's own design-system row naming another workspace's or the deployment's logo key gives the draft no logo, and no such object is fetched (the S3 reads are recorded at the client's edge). Red on this break: the other scope's object is read. (Plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here; voc-eval3's 03:35, 03:49 lines in voc-lead.md.)
