---
item: 7.535.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_support_erased_between_m2_and_m3_counts_once_in_default
digest: 87abaebb559d067aacfffc3b5bfddba5a36f4cb073e41da2e4f18005208dbf9f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The feedback boards' migration follow-up (on 7.520.00): a supporter erased between M2 and M3 counts once in default, and the audience rebuild no longer refuses into…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_support_erased_between_m2_and_m3_counts_once_in_default
```

## Break

The Break of its REJECT record (`pytest-7ac5a850696b.reject-1.md`): the same rule broken, which the rewritten test now reports at its own assertion.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/boards_rekey.py b/voc-datalake/lambda/jobs/retention/boards_rekey.py
--- a/voc-datalake/lambda/jobs/retention/boards_rekey.py
+++ b/voc-datalake/lambda/jobs/retention/boards_rekey.py
@@ -67,7 +67,7 @@
     source = row.get(MIGRATED_FROM)
     if not isinstance(source, Mapping) or 'pk' not in source:
         return {}
-    return {MIGRATED_FROM: {'pk': source['pk'], 'sk': support_key(request_id, support_id)['sk']}}
+    return {MIGRATED_FROM: dict(source)}  # voc-eval3 break
 
 
 def request_id_of(row: Mapping[str, Any]) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py F    [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py:581: in test_a_support_erased_between_m2_and_m3_counts_once_in_default
E   AssertionError: {'status': 'refused', 'step': 'feature-boards', 'applied': True, 'checked_at': '2026-12-19T12:00:00.871907+00:00', ...}
E   assert ('refused', N...mily_differs') == ('ready', 'copied', None)
E     
E     At index 0 diff: 'refused' != 'ready'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_support_erased_between_m2_and_m3_counts_once_in_default
========================= 1 failed, 1 warning in 0.98s =========================
```

## Green

After `boards_rekey.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]
========================= 1 passed, 1 warning in 1.04s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]
========================= 1 passed, 1 warning in 1.00s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]
========================= 1 passed, 1 warning in 1.01s =========================
```

## Reasons

M2 copies sam's +1; one erasure job then re-keys the deployment's +1 and default's copy to ONE key (the job's and the request's, ``erased_support_id``), default's keeping its copy markers with ``migrated_from.sk`` the new key. M3's delta finds the deployment's re-keyed +1 at that key, the migration's own copy (the engine's ``_ours``), and puts it again over it (``recopied``), never as a new row: default keeps exactly one +1 for sam, and its totals stay what they were before the delta. Real path: voc-retention's erasure job (jobs/retention/boards.py, boards_rekey.py, runs.py, handler.py) through its handler over moto's tables, and M2's and M3's feature-boards step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (7 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.535.00, after its REJECT (voc-eval3/1): 7.560.00 (75e92aa4a) rewrote the test to that record's named fix. On the record's own Break the test is now red at its own assertion, inside the test function (the innermost frame), not in a helper; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which hold for the rewritten test.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
