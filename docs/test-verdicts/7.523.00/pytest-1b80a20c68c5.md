---
item: 7.523.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key0-delta_not_built]
digest: b11e951f9fc95e100c2b56ed9bc6a32936778af3943dbfa41d2d4d61d27999e3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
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

A company persona's gone copy is applied too, its avatars' S3 copies not built. (Refitted at train 38: the line moved with 7.524.00's library delta.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3258,1 +3258,1 @@
-                                 'participant_asks', 'feedback_forms', 'library'})
+                                 'participant_asks', 'feedback_forms', 'library', PERSONA_LIBRARY})
```

## Red

```
_ test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key0-delta_not_built] _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:567: in test_nothing_expires_while_any_gone_source_stops_m3
    assert report.get('reason') == reason
E   AssertionError: assert None == 'delta_not_built'
E    +  where None = <built-in method get of dict object at 0xe8b6eeea2580>('reason')
E    +    where <built-in method get of dict object at 0xe8b6eeea2580> = {'status': 'ready', 'step': 'delta-gone', 'applied': True, 'checked_at': '2026-12-09T12:00:01.003484+00:00', ...}.get
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key0-delta_not_built]
============================== 1 failed in 1.10s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key0-delta_not_built]
============================== 1 passed in 0.89s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 1.08s ===============================
```

## Reasons

- **tests_item**: a gone company persona stops M3 `delta_not_built` before any delete, the breaker's copy beside it kept.
- **real_path**: the migration copy's own delta-gone step (`scripts/workspaces/migrate_copy.py`: the judging walk, `gone_verdict`, the apply and its pins checks) in M3's delta pass, through the store's real wiring on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
