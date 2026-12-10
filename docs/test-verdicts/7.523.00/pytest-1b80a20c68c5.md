---
item: 7.523.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key0-delta_not_built]
digest: f5490b387e45475c06c8b1333e0d824b82579af10fd30a973deb53b4be8fde57
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: b00a9ee68
tree: ce31f8918d37edb802b39cb820b2dfe80f697a53
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, M3's delta for `feedback_forms` (7.551.00, voc-lead's 09:36 12-09 (2)): each gone copy of a form's rows
(its `FORM#` row, revisions, funnel counters, saved reports, a test response) is deleted with its contentless
tombstone, as a conversation's; a gone pin form whose pins' copy in default (`WS#{d}#PINS#{form}`) holds a row stops
M3 by name (`delta_gone_pins_kept`), judged before any delete and checked again before its copy's delete in the
apply; only a pin form's id (the hard delete's own rule) is a pin form.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key0-delta_not_built]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A review link's gone copy (`docshares`) is taken for applied, though its apply is not built. (Refitted at train 39, b00a9ee68: the company personas' apply is built since 7.531.00, so the case's family whose apply is not built is now a review link's; train 38's break put the personas in the list.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3302,2 +3302,2 @@
-GONE_APPLIED: Final = frozenset({'circuits', 'web_review_methods', 'conversations', 'import_runs',
-                                 'participant_asks', 'feedback_forms', 'library', PERSONA_LIBRARY})
+GONE_APPLIED: Final = frozenset({'circuits', 'web_review_methods', 'conversations', 'import_runs',
+                                 'participant_asks', 'feedback_forms', 'library', PERSONA_LIBRARY, 'docshares'})
```

## Red

```
_ test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key0-delta_not_built] _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:568: in test_nothing_expires_while_any_gone_source_stops_m3
    assert report.get('reason') == reason
E   AssertionError: assert None == 'delta_not_built'
E    +  where None = <built-in method get of dict object at 0xfcb2258e4a40>('reason')
E    +    where <built-in method get of dict object at 0xfcb2258e4a40> = {'status': 'ready', 'step': 'delta-gone', 'applied': True, 'checked_at': '2026-12-10T12:00:00.925899+00:00', ...}.get
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key0-delta_not_built]
============================== 1 failed in 1.03s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key0-delta_not_built]
============================== 1 passed in 0.89s ===============================
```

```
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 1.10s ===============================
```

## Reasons

- **tests_item**: a gone company persona stops M3 `delta_not_built` before any delete, the breaker's copy beside it kept.
- **real_path**: the migration copy's own delta-gone step (`scripts/workspaces/migrate_copy.py`: the judging walk, `gone_verdict`, the apply and its pins checks) in M3's delta pass, through the store's real wiring on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree ce31f891 at b00a9ee68 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
