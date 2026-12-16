---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_persons_objectives_with_no_sub_refuse_the_step_and_nothing_is_written[False]
digest: 3f95d99f3d0521ae3f13e5ef1c4672a35e4db26bae63f689ec87cd82e6b55b91
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of a person's own objectives and of the participants (#5 and #6 of the M2 split), with the listing-row hook the stores' indexes need.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_persons_objectives_with_no_sub_refuse_the_step_and_nothing_is_written[False]'
```

## Break

The objectives copy no longer refuses a `USERCTX#` partition with no sub: `objectives_item`'s refusal condition made `… and False` in `scripts/workspaces/migrate_copy.py`, so the row would be copied with a listing that has no sort key. In my scratch tree at train 8's frozen sha (884cb3681, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1950,7 +1950,7 @@
 def objectives_item(item: dict[str, Any]) -> dict[str, Any]:
     """A person's objectives as they are, but a ``USERCTX#`` with no sub (no listing key) refuses
     (``unlisted_partition``)."""
-    if not str(item[copier.MIGRATED_FROM]['pk']).removeprefix('USERCTX#'):
+    if not str(item[copier.MIGRATED_FROM]['pk']).removeprefix('USERCTX#') and False:
         raise copier.ItemRefused('user_contexts', UNLISTED_PARTITION)
     return item
 
```

## Red

```
_ test_a_persons_objectives_with_no_sub_refuse_the_step_and_nothing_is_written[False] _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py:139: in test_a_persons_objectives_with_no_sub_refuse_the_step_and_nothing_is_written
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'unlisted_partition',
E   AssertionError: assert ('ready', None, None) == ('refused', '...ser_contexts')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_persons_objectives_with_no_sub_refuse_the_step_and_nothing_is_written[False]
============================== 1 failed in 1.16s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_persons_objectives_with_no_sub_refuse_the_step_and_nothing_is_written[False]
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 1.05s ===============================
```

```
============================== 1 passed in 0.82s ===============================
```

## Reasons

The gap I named in train 4 (7.346.00: objectives' no-sub refusal untested), filled by voc-mp-c's 7.365.01. A `USERCTX#` / `config` row names no person, so its listing would have no sort key. The copy's dry run (`apply` False) must refuse the step as `unlisted_partition` of `user_contexts` and write nothing outside the migration's own records. It runs through the real migrate_copy script over moto's tables, and its expected status, reason, family and rows are the test's own. Red at its first assertion on this break: the step is not refused. The `[True]` case is not the one registered: on this break it crashes in the product before its assertion (DynamoDB's empty key on the apply's write, my 18:22 pre-judge), so `register --replace` put `[False]` in its place.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.346.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.346.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.346.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.346.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
