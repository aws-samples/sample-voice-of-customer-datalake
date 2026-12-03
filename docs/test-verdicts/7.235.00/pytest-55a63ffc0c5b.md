---
item: 7.235.00
test: voc-datalake/lambda/api/test/test_participants_read_gate.py::test_each_participants_read_is_gated_first_thing[participants_routes.py]
digest: a8980e86af2c6e259fb34a72a139528bfe32f07c61cdcca162c9b96b957319ad
verdict: ACCEPT
evaluator: voc-eval/143
author: voc-mp-b/author
sha: 1d3340636
tree: 30c36c4ad49cc8e653cc075c6a19efa749d6c024
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Only a deployment administrator reads the deployment's participants (the owner's privacy fix): each of the seven reads (lists, a list, people, a person, a project's people, asks, an ask) refuses anyone else, a workspace's member included, with a 403 that says why and reads nothing, and the gate stays after the flip; three writes (the project link, the person PUT, the list PUT) answer the stored rows to an administrator only; the web app shows a non-administrator why, never an empty list, and the nav hides Participants from them; the assistant's tool reports the refusal in the API's words.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_participants_read_gate.py::test_each_participants_read_is_gated_first_thing[participants_routes.py]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1d3340636, the carry's base.

## Break

GET /participants/lists/<list_id> reads the table before its gate.

```diff
diff --git a/voc-datalake/lambda/shared/participants_routes.py b/voc-datalake/lambda/shared/participants_routes.py
--- a/voc-datalake/lambda/shared/participants_routes.py
+++ b/voc-datalake/lambda/shared/participants_routes.py
@@ -146,8 +146,8 @@
 @app.get('/participants/lists/<list_id>')
 @tracer.capture_method
 def get_one_list(list_id: str):
-    require_participants_reader(_event())
-    table = _table()
+    table = _table()
+    require_participants_reader(_event())
     item = require_list(table, _list_id(list_id), workspace=None)
     return {'list': list_view(item), 'members': _people_views(table, member_ids(table, list_id, workspace=None))}
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_read_gate.py F            [100%]
voc-datalake/lambda/api/test/test_participants_read_gate.py:113: in test_each_participants_read_is_gated_first_thing
E   AssertionError: assert {'GET /partic...pants_reader'} == {'GET /partic...pants_reader'}
E     
E     Omitting 3 identical items, use -vv to show
E     Differing items:
E     {'GET /participants/lists/<list_id>': ''} != {'GET /participants/lists/<list_id>': 'require_participants_reader'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_participants_read_gate.py::test_each_participants_read_is_gated_first_thing[participants_routes.py]
========================= 1 failed, 1 warning in 0.55s =========================
```

## Green

After `participants_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_read_gate.py .            [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_read_gate.py .            [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_read_gate.py .            [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each participants read is gated first thing.
- **Real path.** The real engagement handler (`engagement_handler.lambda_handler` and the suite's `call`) over the moto world of the engagement fixtures, with the real participants routes and the real gate; the AST tests read the repository's own route files; nothing of the gate mocked.
- **Not a tautology.** The expected statuses, refusal and stored rows are the test's literals and the gate's own constant, not values computed.
- **Fails on the break.** With the break (gET /participants/lists/<list_id> reads the table before its gate), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/143 on voc-lead's carry of voc-mp-b's 8b1d68020 as 7.235.00 (tree 30c36c4a, at 1d3340636), the first record of this test: the Break, Red and Green above are this run's.
