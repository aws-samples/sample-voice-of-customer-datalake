---
item: 7.454.00
test: voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_the_send_jobs_reads_and_writes_reach_the_workspaces_ask
digest: 046f77828f34d40abce01a936cd1abd4110e7eef8a044fe4fe9ee4dec20dc8ad
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b769940adad37be8664bf7d749e78f6a89ff5747
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The asks get their workspace form: an ask, its recipients and their mirrors and its listing are a workspace's own (the daily send counts stay the deployment's: one sending account, one quota), every…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_the_send_jobs_reads_and_writes_reach_the_workspaces_ask
```

## Break

In `voc-datalake/lambda/shared/participants_asks.py`, `ExpressionAttributeValues={':s': status, ':c': ASK_CANCELLED, ':now': now_iso()})` became `ExpressionAttributeValues={':s': 'sent', ':c': ASK_CANCELLED, ':now': now_iso()})  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_asks.py b/voc-datalake/lambda/shared/participants_asks.py
index 7fd22e39e..844fc0c49 100644
--- a/voc-datalake/lambda/shared/participants_asks.py
+++ b/voc-datalake/lambda/shared/participants_asks.py
@@ -264,7 +264,7 @@ def finish_ask(table: Any, ask_id: str, status: str, *, workspace: WorkspaceScop
                              UpdateExpression='SET #s = :s, updated_at = :now',
                              ConditionExpression='attribute_exists(pk) AND #s <> :c',
                              ExpressionAttributeNames={'#s': 'status'},
-                             ExpressionAttributeValues={':s': status, ':c': ASK_CANCELLED, ':now': now_iso()})
+                             ExpressionAttributeValues={':s': 'sent', ':c': ASK_CANCELLED, ':now': now_iso()})  # voc-eval3 break
 
 
 def delete_ask(table: Any, ask: Mapping[str, Any], rows: Sequence[Mapping[str, Any]],
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_________ test_the_send_jobs_reads_and_writes_reach_the_workspaces_ask _________
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py:150: in test_the_send_jobs_reads_and_writes_reach_the_workspaces_ask
    assert (state['status'], mine['counts']['sent']) == ('sending', 1)
E   AssertionError: assert ('sent', Decimal('1')) == ('sending', 1)
E     
E     At index 0 diff: 'sent' != 'sending'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_the_send_jobs_reads_and_writes_reach_the_workspaces_ask
========================= 1 failed, 10 passed in 1.24s =========================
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

voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]

============================== 1 passed in 0.46s ===============================
```

## Reasons

The send job's own calls (its state read, its finish, its counts, a token's live recipient) in a workspace's scope reach that workspace's ask, never the deployment's of the same id. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
