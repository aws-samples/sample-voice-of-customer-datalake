---
item: 7.371.00
test: voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspace_row_naming_another_scopes_logo_gives_no_logo_and_reads_nothing
digest: 697493c10ee07780e194d843b2d09daaab70f898e6edcc20ad37e0543a04798b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspace_row_naming_another_scopes_logo_gives_no_logo_and_reads_nothing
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
_ test_a_workspace_row_naming_another_scopes_logo_gives_no_logo_and_reads_nothing _
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py:178: in test_a_workspace_row_naming_another_scopes_logo_gives_no_logo_and_reads_nothing
    assert not {LOGO_DEPLOYMENT, LOGO_B} & set(_read_keys(spy))
E   AssertionError: assert not ({'company-context/design/logo_dddddddddddd.png', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_bbbbbbbbbbbb.png'} & {'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_1/prototype_8159d41511ecaaeb6711.html', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_bbbbbbbbbbbb.png'})
E    +  where {'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_1/prototype_8159d41511ecaaeb6711.html', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_bbbbbbbbbbbb.png'} = set(['ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_1/prototype_8159d41511ecaaeb6711.html', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_bbbbbbbbbbbb.png'])
E    +    where ['ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_1/prototype_8159d41511ecaaeb6711.html', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_bbbbbbbbbbbb.png'] = _read_keys(<MagicMock id='249574138818112'>)
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"wrapper:474","message":"[JOB] Starting handle_job for project=proj_1, job=job_0123456789abcdef","timestamp":"2026-12-11 12:00:00,504+0000","service":"test-voc","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"wrapper:486","message":"[JOB] Completed handle_job for job=job_0123456789abcdef","timestamp":"2026-12-11 12:00:00,536+0000","service":"test-voc","workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:jobs.py:474 [JOB] Starting handle_job for project=proj_1, job=job_0123456789abcdef
INFO     test-voc:jobs.py:486 [JOB] Completed handle_job for job=job_0123456789abcdef
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspace_row_naming_another_scopes_logo_gives_no_logo_and_reads_nothing
============================== 1 failed in 0.73s ===============================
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

voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]

============================== 1 passed in 0.62s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]

============================== 1 passed in 0.62s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]

============================== 1 passed in 0.60s ===============================
```

## Reasons

The isolation case: a workspace's own design-system row naming another workspace's or the deployment's logo key gives the draft no logo, and no such object is fetched (the S3 reads are recorded at the client's edge). Red on this break: the other scope's object is read. (Plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here; voc-eval3's 03:35, 03:49 lines in voc-lead.md.)
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its Break's own changed lines refitted where only their context moved, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
