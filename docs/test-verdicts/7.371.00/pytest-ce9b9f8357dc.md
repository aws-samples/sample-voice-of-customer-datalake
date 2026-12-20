---
item: 7.371.00
test: voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspaces_draft_reads_its_own_design_system_never_the_deployments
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspaces_draft_reads_its_own_design_system_never_the_deployments
```

## Break

The draft's design system is read in the deployment: `_draft_prototype`'s `_prototype_org_sections(…, workspace=workspace)` made `workspace=None` in `jobs/document_generator/handler.py`. In my scratch tree at train 10's frozen sha (6aea60dc2, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -1905,7 +1905,7 @@
     # The draft's own scope's design system (a workspace's, since 3h-S7's data item; never the deployment's for it).
     with_design_system = (base.get(DERIVATION_FIELD) or {}).get('design_system_included') is not False
     design_system_section, company_context_section = _prototype_org_sections(
-        grounding, with_design_system=with_design_system, workspace=workspace)
+        grounding, with_design_system=with_design_system, workspace=None)
     # The logo uploaded now, as a revision does (7.00.00): the model keeps the placeholder, the image is inlined
     # after; with none to use any more, the model draws a wordmark where the base showed the logo. The logo belongs
     # to the design system: the draft's own scope's, never another's.
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py F [100%]
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py:146: in test_a_workspaces_draft_reads_its_own_design_system_never_the_deployments
E   assert (False, True) == (True, False)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspaces_draft_reads_its_own_design_system_never_the_deployments
========================= 1 failed, 1 warning in 0.69s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

## Reasons

A workspace's draft job, with its own and the deployment's design systems both stored, sends the model its own design system and none of the deployment's. Real job over moto's tables, the model faked at its edge; the expected texts are the test's seeds. Red on this break: the prompt carries the deployment's design system. (Plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here; voc-eval3's 03:35, 03:49 lines in voc-lead.md.)
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8), for its own evaluator, voc-eval3: train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.618.00 (at 0e0dec2a1, tree 15c13dce): train 7.618.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
