---
item: 7.615.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_radar.py::test_an_earlier_releases_one_entry_cursor_resumes_from_where_it_stood
digest: aa3912213c5de377c0644b08deb2a7a0f29f2a394a3745a84608466bbf39c788
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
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

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_radar.py::test_an_earlier_releases_one_entry_cursor_resumes_from_where_it_stood
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

The old cursor's place ignored (my pre-judge's break towned 1). In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_export/entities.py
+++ b/voc-datalake/lambda/jobs/workspace_export/entities.py
@@ -602,1 +602,1 @@
-            page = radar.query('pk', radar_owned_pk(self.scope), Limit=RADAR_OWNED_PAGE, **start(here['owned_start']))
+            page = radar.query('pk', radar_owned_pk(self.scope), Limit=RADAR_OWNED_PAGE, **start(None))
```

## Red

```
____ test_an_earlier_releases_one_entry_cursor_resumes_from_where_it_stood _____
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_radar.py:144: in test_an_earlier_releases_one_entry_cursor_resumes_from_where_it_stood
    assert sorted((row['pk'], row['sk']) for row in rows) == [(f'{ours}#RADARSCAN#rival', 'STATE')]
E   AssertionError: assert [('WS#ws_01JC...al', 'STATE')] == [('WS#ws_01JC...al', 'STATE')]
E     
E     At index 0 diff: ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#RADAR#rival#RELEASES', '2026-12-01') != ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#RADARSCAN#rival', 'STATE')
E     Left contains one more item: ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#RADARSCAN#rival', 'STATE')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_radar.py::test_an_earlier_releases_one_entry_cursor_resumes_from_where_it_stood
============================== 1 failed in 0.91s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_radar.py::test_an_earlier_releases_one_entry_cursor_resumes_from_where_it_stood
============================== 1 passed in 0.99s ===============================
```

```
============================== 1 passed in 1.02s ===============================
```

```
============================== 1 passed in 0.90s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (the old cursor's place ignored (my pre-judge's break towned 1)).
- **real_path**: it drives the product's own code (entities.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
