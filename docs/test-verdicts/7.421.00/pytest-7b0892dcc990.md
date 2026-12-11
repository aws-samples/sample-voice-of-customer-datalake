---
item: 7.421.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_voice_sessions_pointer_moves_with_its_project_and_its_session_row_stays
digest: b50a3402fbb058b99fe342ac659d29ba7b8dabc97041d8c86d6827b42ebcc675
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 688a5a0a4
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

The follow-ups train 18's reviews left the voc-projects wave (7.408.00 to 7.412.00): the M3 and flip preconditions named, one hold renewal made true, 7.412.00's two tests made registrable, and the wa…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_voice_sessions_pointer_moves_with_its_project_and_its_session_row_stays
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 20's frozen tip with its two staged landing fixes (voc-mp-c's rerun assert and voice assert), on Python 3.15.2. The author's tree was not edited. Recorded at 23b785e67, for voc-eval2, whose session was not running (voc-lead's ask).

## Break

A voice session's pointer is copied into the session's own partition in default (`WS#{d}#VOICE#{session}`), not under its project.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_projects.py b/voc-datalake/scripts/workspaces/migration_projects.py
--- a/voc-datalake/scripts/workspaces/migration_projects.py
+++ b/voc-datalake/scripts/workspaces/migration_projects.py
@@ -312,6 +312,8 @@
     the keys' rewrite left it, naming default's copies of its objects (migration_row_objects.py ``rewritten``)."""
     source = item[copier.MIGRATED_FROM]
     if source['pk'] != SERIES_REGISTRY_PK:
+        if str(source['sk']).startswith('VOICE#'):  # voc-eval break
+            return {**objects.rewritten(item), 'pk': str(item['pk']).split('#PROJECT#')[0] + '#' + str(source['sk'])}
         return objects.rewritten(item)  # naming default's copies of its objects (P2), if it names any
     project, series, listed_at = series_listing({**item, 'sk': source['sk']})
     scope = WorkspaceScope(str(item['pk']).split('#', 2)[1])
```

## Red

```
_ test_a_voice_sessions_pointer_moves_with_its_project_and_its_session_row_stays _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_projects.py:137: in test_a_voice_sessions_pointer_moves_with_its_project_and_its_session_row_stays
    assert (f'WS#{ws}#PROJECT#proj_1', 'VOICE#vs_1') in copies
E   AssertionError: assert ('WS#ws_01M9JFJYBSDY6SP3SQ7AMB6RX0#PROJECT#proj_1', 'VOICE#vs_1') in {('WS#ws_01M9JFJYBSDY6SP3SQ7AMB6RX0#DCOMMENTS#proj_1#ser_aaaaaaaaaaaaaaaaaaaaaaaa', 'THREAD#thr_1'): {'pk': 'WS#ws_01M...0#PROJECT#proj_1', 'sk': 'META', 'name': 'Atlas', 'gsi1pk': 'WS#ws_01M9JFJYBSDY6SP3SQ7AMB6RX0#TYPE#PROJECT', ...}, ...}
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_voice_sessions_pointer_moves_with_its_project_and_its_session_row_stays
============================== 1 failed in 1.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_voice_sessions_pointer_moves_with_its_project_and_its_session_row_stays
============================== 1 passed in 1.04s ===============================
```

```
============================== 1 passed in 1.03s ===============================
```

```
============================== 1 passed in 1.11s ===============================
```

## Reasons

- **Tests the item.** A voice sessions pointer moves with its project and its session row stays.
- **Real path.** The real operator step (`migrate_copy.py`'s projects step, `migration_projects.py`, the row-object path) against moto; only the hold's renewal and the object copy are wrapped to count calls, both still calling the real ones.
- **Not a tautology.** The expected counts, keys and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a voice session's pointer is copied into the session's own partition in default (`WS#{d}#VOICE#{session}`), not under its project), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 20 as 7.421.00 (at 23b785e67, tree 233b7549), for voc-eval2, whose session was not running: the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.421.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.421.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.421.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
