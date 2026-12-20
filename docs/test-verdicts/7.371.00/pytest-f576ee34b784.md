---
item: 7.371.00
test: voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspace_row_naming_another_scopes_logo_gives_no_logo_and_reads_nothing
digest: 84c66c5bbc8a94e2f09c053497922f27a91c97cd692a6f02d5bf3c773d9e0fc4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 0e0dec2a1
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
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
--- a/voc-datalake/lambda/shared/company_logo.py
+++ b/voc-datalake/lambda/shared/company_logo.py
@@ -82,7 +82,7 @@
     ``company-context/design/``, or ``ws/{ws}/`` before it), else None: never another scope's key, nor one that only
     starts with the prefix (a reference's ``logo_preview_*``). The settings API signs, promotes, keeps and drafts by
     it too (api/settings_handler.py), so a row it shows a logo for is one a prototype carries."""
-    prefix = re.escape(scoped_object_key(workspace, LOGO_KEY_PREFIX))
+    prefix = r'(?:ws/ws_[0-9A-Z]{26}/)?' + re.escape(LOGO_KEY_PREFIX) if workspace is not None or True else ''
     return value if isinstance(value, str) and re.fullmatch(prefix + _UPLOADED_LOGO_TAIL, value) else None
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py F [100%]
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py:178: in test_a_workspace_row_naming_another_scopes_logo_gives_no_logo_and_reads_nothing
E   AssertionError: assert not ({'company-context/design/logo_dddddddddddd.png', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_bbbbbbbbbbbb.png'} & {'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_1/prototype_8159d41511ecaaeb6711.html', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_bbbbbbbbbbbb.png'})
E    +  where {'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_1/prototype_8159d41511ecaaeb6711.html', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_bbbbbbbbbbbb.png'} = set(['ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_1/prototype_8159d41511ecaaeb6711.html', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_bbbbbbbbbbbb.png'])
E    +    where ['ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_1/prototype_8159d41511ecaaeb6711.html', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_bbbbbbbbbbbb.png'] = _read_keys(<MagicMock id='262859443059888'>)
FAILED voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspace_row_naming_another_scopes_logo_gives_no_logo_and_reads_nothing
========================= 1 failed, 1 warning in 0.66s =========================
```

## Green

After `company_logo.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

## Reasons

The isolation case: a workspace's own design-system row naming another workspace's or the deployment's logo key gives the draft no logo, and no such object is fetched (the S3 reads are recorded at the client's edge). Red on this break: the other scope's object is read. (Plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here; voc-eval3's 03:35, 03:49 lines in voc-lead.md.)
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its Break's own changed lines refitted where only their context moved, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8), for its own evaluator, voc-eval3: train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.618.00 (at 0e0dec2a1, tree 15c13dce): train 7.618.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
