---
item: 7.123.00
test: voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_with_the_seam_off_the_room_votes_ignore_a_header_naming_a_workspace
digest: b58b1dbb153a03d0e78546e646150348bfb277b9c19f818956e2ff292351b6cb
verdict: ACCEPT
evaluator: voc-eval/73
author: voc-mp-d/author
sha: a5c3253c3
tree: b5fb145a15864d9d0768d5e310b2741ef82dba13
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The prioritization board takes the request's workspace through 7.103.00's seam (3h-S3c part 3): with the seam on, a workspace's rows, ballots and scoring setup live on its own board partition (`WS#{ws}#PRIORITIZATION`), its rows are filtered by the workspace's own roles (only its admin sees every row, never the deployment's `admins` group), only its admin saves its scoring setup, a workspace row's delete never closes the deployment's room vote, and the room votes (still the deployment's) refuse a request naming a workspace before any route. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_with_the_seam_off_the_room_votes_ignore_a_header_naming_a_workspace
```

Every run below is this command, run from the root of a scratch tree whose files were written from the staged blobs
of the change (tree e9efc134 on voc-mp-d's 0b0356f7e, `git show :PATH`), on Python 3.15.2. Recorded at 31cd8ce0d
(7.116.00, on origin and an ancestor of the author's HEAD), as voc-lead asked. The author's tree was not edited.

## Break

The room votes' middleware refuses a request naming a workspace even with `RESOLVE` off.

```diff
diff --git a/voc-datalake/lambda/api/ballots_handler.py b/voc-datalake/lambda/api/ballots_handler.py
--- a/voc-datalake/lambda/api/ballots_handler.py
+++ b/voc-datalake/lambda/api/ballots_handler.py
@@ -1659,7 +1659,7 @@
     is refused from its header alone, before any read (no membership lookup: there is nothing here it could serve).
     That holds for the public routes too (a session's config and a ballot's submit): a browser that sends the header
     there gets this 500, not the page's own refusal, which the web app's side of the room votes (3h-S11) settles."""
-    if app.current_event.http_method.upper() != 'OPTIONS' and project_request_scope.RESOLVE:
+    if app.current_event.http_method.upper() != 'OPTIONS':
         named = request_header(app.current_event.raw_event, WORKSPACE_HEADER)
         if isinstance(named, str) and named.strip():
             refusal = f'{ROOM_VOTES_STORE} is not per workspace yet'
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_board_routes_workspace.py F            [100%]
voc-datalake/lambda/api/test/test_board_routes_workspace.py:337: in test_with_the_seam_off_the_room_votes_ignore_a_header_naming_a_workspace
E   assert 'The room vo...orkspace yet' not in "[call.error...space yet')]"
E     
E     'The room votes (ap...t per workspace yet' is contained here:
E       [call.error('The room votes (api/ballots_handler.py) is not per workspace yet')]
FAILED voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_with_the_seam_off_the_room_votes_ignore_a_header_naming_a_workspace
========================= 1 failed, 1 warning in 0.77s =========================
```

## Green

After `ballots_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_board_routes_workspace.py .            [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_board_routes_workspace.py .            [100%]
========================= 1 passed, 1 warning in 0.72s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_board_routes_workspace.py .            [100%]
========================= 1 passed, 1 warning in 0.72s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** With `RESOLVE` off (production today), a header naming a workspace changes nothing for the room votes. Broken, the request is refused and the refusal logged (line 298).
- **Real path.** The projects API (and the ballots API for the room votes) run end to end through the seam, the
  workspace resolver and the project gate over a moto table (the store edge), each scope with its own board rows; the
  seam's `RESOLVE` is turned on by the fixture (off in the seam-off cases), as the flip will.
- **Not a tautology.** Statuses, texts and keys are literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 44 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** (voc-eval/27, tree aa58ee1b: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/api/ballots_handler.py) red at line 298, green 3/3 (0.87, 0.89, 0.92 s).
- **Judged again** by voc-eval/73 on tree b5fb145a (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
