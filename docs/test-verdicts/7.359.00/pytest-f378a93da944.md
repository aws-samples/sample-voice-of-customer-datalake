---
item: 7.359.00
test: voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspaces_replayed_draft_finds_its_own_attempt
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

A prototype's draft is started and drafted in its workspace (3h-S7's drafts, part 2, of docs/multi-workspace.md's project plan).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspaces_replayed_draft_finds_its_own_attempt
```

## Break

The request's workspace dropped where the slice threads it: in `jobs/document_generator/handler.py`, `Key={'pk': project_pk(project_id, workspace=workspace), 'sk': f'{sk_prefix}{document_id}'},` hands `workspace=None` (the deployment's) instead. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -1098,7 +1098,7 @@
     client-supplied id here without a separate ownership check. Read in ``workspace``'s project.
     """
     resp = projects_table.get_item(
-        Key={'pk': project_pk(project_id, workspace=workspace), 'sk': f'{sk_prefix}{document_id}'},
+        Key={'pk': project_pk(project_id, workspace=None), 'sk': f'{sk_prefix}{document_id}'},
     )
     return resp.get('Item') or None
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py F [100%]
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py:192: in test_a_workspaces_replayed_draft_finds_its_own_attempt
E   AssertionError: assert {'success': F...nger exists.'} == {'success': T...456789abcdef'}
E     
E     Differing items:
E     {'success': False} != {'success': True}
E     Left contains 1 more item:
E     {'error': 'Document generation failed: The prototype version this draft was '
E               'asked on no longer exists.'}
E     Right contains 1 more item:
E     {'draft_id': 'job_0123456789abcdef'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py::test_a_workspaces_replayed_draft_finds_its_own_attempt
========================= 1 failed, 1 warning in 0.66s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_prototype_draft_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

## Reasons

What it asserts: A second delivery finds A's detail and A's object: no second model call. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: the request's workspace dropped where the slice threads it: in `jobs/document_generator/handler.py`, `Key={'pk': project_pk(project_id, workspace=workspace), 'sk': f'{sk_prefix}{document_id}'},` hands `workspace=None` (the deployment's) instead. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 10's frozen 6aea60dc2 (voc-mp-g's 7.370.00 to 7.372.00 edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8), for its own evaluator, voc-eval3: train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.618.00 (at 0e0dec2a1, tree 15c13dce): train 7.618.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
