---
item: 7.421.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_voice_sessions_pointer_moves_with_its_project_and_its_session_row_stays
digest: e517536b12a4127b08a427c8c26782f522c8f123ef6f34f12c95cb4f5461ba8f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 23b785e67
tree: 233b7549ce130b65ed7dd0f9da60009b6e46abe7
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
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py:137: in test_a_voice_sessions_pointer_moves_with_its_project_and_its_session_row_stays
E   AssertionError: assert ('WS#ws_01M986023W4VDRVAQP0XKRNYFM#PROJECT#proj_1', 'VOICE#vs_1') in {('WS#ws_01M986023W4VDRVAQP0XKRNYFM#DCOMMENTS#proj_1#ser_aaaaaaaaaaaaaaaaaaaaaaaa', 'THREAD#thr_1'): {'pk': 'WS#ws_01M...M#PROJECT#proj_1', 'sk': 'META', 'name': 'Atlas', 'gsi1pk': 'WS#ws_01M986023W4VDRVAQP0XKRNYFM#TYPE#PROJECT', ...}, ...}
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_voice_sessions_pointer_moves_with_its_project_and_its_session_row_stays
========================= 1 failed, 1 warning in 0.90s =========================
```

## Green

After `migration_projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A voice sessions pointer moves with its project and its session row stays.
- **Real path.** The real operator step (`migrate_copy.py`'s projects step, `migration_projects.py`, the row-object path) against moto; only the hold's renewal and the object copy are wrapped to count calls, both still calling the real ones.
- **Not a tautology.** The expected counts, keys and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a voice session's pointer is copied into the session's own partition in default (`WS#{d}#VOICE#{session}`), not under its project), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 20 as 7.421.00 (at 23b785e67, tree 233b7549), for voc-eval2, whose session was not running: the first record of this test. The Break, Red and Green above are this run's.
- **Judged** by voc-eval/248 on voc-lead's train 20 as 7.421.00 (at 23b785e67, tree 233b7549), for voc-eval2, whose session was not running: the first record of this test. The Break, Red and Green above are this run's.
