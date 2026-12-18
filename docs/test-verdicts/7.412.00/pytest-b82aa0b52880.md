---
item: 7.412.00
test: voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_with_the_switch_off_a_workspace_library_still_links_no_project
digest: fc40792c72aa092a0b4fd02f3f7e83058e93f69cfb72955990197f0f38f361bb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The voc-projects wave's P5, a blocker of the flip: the Documents Library links a workspace's own projects once the projects' switch is on.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_with_the_switch_off_a_workspace_library_still_links_no_project
```

## Break

In `voc-datalake/lambda/shared/library_routes.py`, `NOT_IN_A_WORKSPACE_CODE: Final = 'project_link_unavailable'` became `NOT_IN_A_WORKSPACE_CODE: Final = 'voc_eval3_wrong_code'`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/library_routes.py b/voc-datalake/lambda/shared/library_routes.py
--- a/voc-datalake/lambda/shared/library_routes.py
+++ b/voc-datalake/lambda/shared/library_routes.py
@@ -95,7 +95,7 @@
 #: Its code, for the frontend to read rather than the words above. Until the frontend matches it (a follow-up: the
 #: Library page's ``BY_CODE`` in src/pages/Library/libraryErrors.ts, and ``isLinkRefusedHere`` in
 #: workspace/projectLinks.ts), the interview save matches the words and the item editor shows its generic refusal.
-NOT_IN_A_WORKSPACE_CODE: Final = 'project_link_unavailable'
+NOT_IN_A_WORKSPACE_CODE: Final = 'voc_eval3_wrong_code'
 _SORTS: Final = ('newest', 'oldest', 'title', 'doc_date')
 _WORD: Final = re.compile(r'[\w-]{3,}', re.UNICODE)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_routes_workspace.py F          [100%]
voc-datalake/lambda/api/test/test_project_routes_workspace.py:413: in test_with_the_switch_off_a_workspace_library_still_links_no_project
E   AssertionError: assert (400, 'voc_ev...rkspace yet.') == (400, 'projec...rkspace yet.')
E     
E     At index 1 diff: 'voc_eval3_wrong_code' != 'project_link_unavailable'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_with_the_switch_off_a_workspace_library_still_links_no_project
========================= 1 failed, 1 warning in 0.86s =========================
```

## Green

After `library_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

## Reasons

Every deployment today: a workspace holds no project of its own, so the link is refused by name, and the deployment's library links the deployment's project as before. The refusal carries its code, which the Library page reads (never its words). Real path: the Documents Library's routes through the API's handler (shared/library_routes.py) over moto's tables, the projects' switch on or off as each case sets it; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.412.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.412.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
