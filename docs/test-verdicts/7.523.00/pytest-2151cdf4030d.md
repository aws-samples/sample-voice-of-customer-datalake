---
item: 7.523.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_pins_the_deployment_still_holds_keep_a_pin_form_whatever_the_steps_order
digest: 080ca0323279a0efd68cdd4cb1bc7e6aaa922c347f847932d2b7acd3ed666258
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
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

(Registered under 7.523.00 too, as the replacement of its retired `test_pins_only_in_the_deployment_never_keep_a_pin_form_whose_pins_copy_is_empty`: the same run, judged on 7.532.00's fix revert.) 3h-M3, M3's delta-gone step (7.563.00, landed as 7.532.00; voc-lead's 23:19 (3), kind fix proposed): the pins rule no longer depends
on the copy steps' order (a gone pin form is kept while the deployment still holds its pins, not only default's copy of
them); a judging walk's refused verdict is judged again by the next run once its cause is gone, instead of keeping every
rerun of its freeze stopped; a deleted form's copy leaves no routing row.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_pins_the_deployment_still_holds_keep_a_pin_form_whatever_the_steps_order
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 39 tree (b00a9ee68), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The fix reverted: its own change to `scripts/workspaces/migrate_copy.py` undone, the code as it stood at 7.559.00 (landed as 7.531.00). (Refitted at train 39: 7.535.00 added `BOARDS_WITHOUT_COPY` to `RUN_FIELDS`, which the revert keeps; the comments name 7.557.00 by its landing number, 7.530.00.) The revert's comment-only hunk on the `feedback_forms` family's comment is left out, as the landing reworded it. (Refitted at train 47's (A), 688a5a0a4: The revert of the pins-kept fix as recorded, hunk for hunk, but for its two docstring-only hunks (on gone_on_page and gone_verdict) whose docstrings were reworded since and which change no code; the code hunks (RUN_FIELDS' judged, _pins_kept back to default's pins only, the judged-again reset removed) apply as they are.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -620,7 +620,7 @@
-    ``stop`` (which adds what was done so far): the lock yielded or held (its reason); default no longer the
-    migration's ``migrating`` workspace (``default_not_migrating``); an AWS fault, a throttle or a conflict (the step's
-    error, by its code); a family default holds otherwise (``differs``, for a step that compares; else it goes up); in
-    the delta-gone apply, a gone pin form whose pins hold rows now (``delta_gone_pins_kept``), a gone library
-    item whose passages stand (``delta_gone_chunks_kept``), and an object copy's delete refused or found changed (by
-    the object engine's names)."""
-    try:
+    ``stop`` (which adds what was done so far): the lock yielded or held (its reason); default no longer the
+    migration's ``migrating`` workspace (``default_not_migrating``); an AWS fault, a throttle or a conflict (the step's
+    error, by its code); a family default holds otherwise (``differs``, for a step that compares; else it goes up); in
+    the delta-gone apply, a gone pin form whose pins' copy now holds rows (``delta_gone_pins_kept``), a gone library
+    item whose passages stand (``delta_gone_chunks_kept``), and an object copy's delete refused or found changed (by
+    the object engine's names)."""
+    try:
@@ -652,7 +652,7 @@
-RUN_FIELDS: Final = ('step', 'status', 'outcome', 'reason', 'error_code', 'workspace_id', 'created_at', 'members',
-                     'families', 'family', 'pages', 'left_behind', 'objects_copied', 'operator', 'plugins', 'enabled',
-                     'tokens', 'copied', 'gone', 'read', 'expired', 'deleted', 'waiting', 'board_audience',
-                     'objects_deleted', 'judged', BOARDS_WITHOUT_COPY)
-
-
-def run_record(holder: str, report: Mapping[str, Any], release: str, at: str,
+RUN_FIELDS: Final = ('step', 'status', 'outcome', 'reason', 'error_code', 'workspace_id', 'created_at', 'members',
+                     'families', 'family', 'pages', 'left_behind', 'objects_copied', 'operator', 'plugins', 'enabled',
+                     'tokens', 'copied', 'gone', 'read', 'expired', 'deleted', 'waiting', 'board_audience',
+                     'objects_deleted', BOARDS_WITHOUT_COPY)
+
+
+def run_record(holder: str, report: Mapping[str, Any], release: str, at: str,
@@ -3480,8 +3480,7 @@
-#: source whose copy has no ``ttl`` is no expiry, so it stops M3 (counted ``{family}#no_ttl``).
-EXPIRES_BY_TTL: Final = frozenset({'import_runs'})
-NO_TTL: Final = '#no_ttl'
-#: A gone pin form whose pins still hold rows (``WS#{d}#PINS#{form}`` or the deployment's ``PINS#{form}``), counted
-#: ``feedback_forms#pins_kept``:
-#: deleting its copy would leave those pins where default's hard delete never looks (unless a prototype row names the
-#: form, 7.530.00), so M3 stops by name.
-PINS_KEPT: Final = '#pins_kept'
+#: source whose copy has no ``ttl`` is no expiry, so it stops M3 (counted ``{family}#no_ttl``).
+EXPIRES_BY_TTL: Final = frozenset({'import_runs'})
+NO_TTL: Final = '#no_ttl'
+#: A gone pin form whose pins' copy (``WS#{d}#PINS#{form}``) still holds rows, counted ``feedback_forms#pins_kept``:
+#: deleting its copy would leave those pins where default's hard delete never looks (unless a prototype row names the
+#: form, 7.530.00), so M3 stops by name.
+PINS_KEPT: Final = '#pins_kept'
@@ -3522,7 +3522,7 @@
-
-
-class PinsKept(Exception):
-    """In the apply, a gone pin form whose pins hold rows now (``_pins_kept``): the apply stops by name
-    (``delta_gone_pins_kept``) before its copy is deleted."""
-
-
+
+
+class PinsKept(Exception):
+    """In the apply, a gone pin form whose pins' copy now holds rows: the apply stops by name
+    (``delta_gone_pins_kept``) before its copy is deleted."""
+
+
@@ -3749,15 +3749,12 @@
-
-def _pins_kept(store: Store, ws: str, table: str, source: Mapping[str, Any]) -> bool:
-    """Whether ``source`` is a pin form's row (``FEEDBACK_FORM`` / ``FORM#pf_…``, a pin form's id: the hard delete's
-    own rule) whose pins hold a row in default (``WS#{ws}#PINS#{form}``) or in the deployment (``PINS#{form}``, which
-    the pins' copy may still bring into default), each read strongly consistent: so the answer is the same whatever
-    order the copy steps ran in."""
-    sk = str(source.get('sk') or '')
-    if table != 'voc-aggregates' or source.get('pk') != 'FEEDBACK_FORM' or not sk.startswith(PIN_FORM_SK_PREFIX):
-        return False
-    form = sk.removeprefix('FORM#')
-    return is_pin_form_id(form) and any(not store.partition_empty(table, pins_pk(form, workspace=scope))
-                                        for scope in (WorkspaceScope(ws), None))
-
-
-def _library_item_row(source: Mapping[str, Any]) -> str | None:
+
+def _pins_kept(store: Store, ws: str, table: str, source: Mapping[str, Any]) -> bool:
+    """Whether ``source`` is a pin form's row (``FEEDBACK_FORM`` / ``FORM#pf_…``, a pin form's id: the hard delete's
+    own rule) whose pins' copy in default (``WS#{ws}#PINS#{form}``) holds a row, read strongly consistent."""
+    sk = str(source.get('sk') or '')
+    if table != 'voc-aggregates' or source.get('pk') != 'FEEDBACK_FORM' or not sk.startswith(PIN_FORM_SK_PREFIX):
+        return False
+    form = sk.removeprefix('FORM#')
+    return is_pin_form_id(form) and not store.partition_empty(table, pins_pk(form, workspace=WorkspaceScope(ws)))
+
+
+def _library_item_row(source: Mapping[str, Any]) -> str | None:
@@ -3905,39 +3905,12 @@
-    read = sum(state['read'] for state in states)
-    verdict = gone_verdict(gone)
-    if verdict:
-        judged = {'read': read, 'pages': pages, JUDGED: verdict['reason'], 'gone': verdict['gone']}
-        stopped = _judged_again_next_run(store, ws, holder, report, now, lock, judged)
-        return stopped or report(m1.REFUSED, workspace_id=ws, read=read, pages=pages, **verdict, **lock.shown())
-    if not gone:
-        return report(m1.READY, outcome=CHECKED, workspace_id=ws, read=read, pages=pages, **lock.shown())
-    return _apply_gone(store, ws, holder, report, now, (max_pages, pages, read), lock)
-
-
-def _judged_again_next_run(store: Store, ws: str, holder: str, report: Callable[..., dict[str, Any]],
-                           now: Callable[[], datetime], lock: LockState,
-                           judged: Mapping[str, Any]) -> dict[str, Any] | None:
-    """A refused judgement is not kept: each deployed table's judging checkpoint is written back to its start (not
-    done, nothing counted), under the hold, so the next run of this freeze walks and judges again once the operator
-    has dealt with what stopped it (else a done checkpoint would keep every rerun stopped); default's ``META`` read
-    first, as every hold does (``_still_migrating``). None, or the stop by name (``_held_or_stopped``: the hold lost,
-    default no longer migrating, an AWS fault) with the refused verdict still in its report and the run's record
-    (``judged``: its reason as ``judged``, its counts, the copies read and the pages), so its cause is never lost."""
-    def reset() -> None:
-        _still_migrating(store, ws)
-        for table in gone_tables():
-            if store.has_table(table):
-                key = copier.checkpoint_key(ws, table, copier.walk_step(DELTA_GONE, store.delta))
-                _checkpointed(store, key, now, None, False, gone={}, read=0)
-
-    def stop(status: str, **fields: Any) -> dict[str, Any]:
-        return report(status, workspace_id=ws, **judged, **fields, **lock.shown())
-
-    return _held_or_stopped(store, holder, reset, lock, stop)
-
-
-#: A refused judging walk's verdict, kept in the report of a run whose reset of the walk then stopped
-#: (``_judged_again_next_run``).
-JUDGED: Final = 'judged'
-#: Why a tombstone's copy went: its source was gone from the deployment at the cut-over (an owner's delete since M2).
-TOMBSTONE_REASON: Final = 'source_gone_since_m2'
-
+    read = sum(state['read'] for state in states)
+    verdict = gone_verdict(gone)
+    if verdict:
+        return report(m1.REFUSED, workspace_id=ws, read=read, pages=pages, **verdict, **lock.shown())
+    if not gone:
+        return report(m1.READY, outcome=CHECKED, workspace_id=ws, read=read, pages=pages, **lock.shown())
+    return _apply_gone(store, ws, holder, report, now, (max_pages, pages, read), lock)
+
+
+#: Why a tombstone's copy went: its source was gone from the deployment at the cut-over (an owner's delete since M2).
+TOMBSTONE_REASON: Final = 'source_gone_since_m2'
+
@@ -4316,9 +4316,9 @@
-
-
-def _refuse_pins_kept(store: Store, ws: str, table: str, family: str | None, source: Mapping[str, Any]) -> None:
-    """Before a gone copy's delete: a pin form whose pins hold rows now (``_pins_kept``: in default or the
-    deployment), written since the walk judged it (the judging walk's checkpoint is kept across the runs of one
-    walk), is never deleted, as its row is how default's hard delete finds those pins: PinsKept."""
-    if family == 'feedback_forms' and _pins_kept(store, ws, table, source):
-        raise PinsKept
-
+
+
+def _refuse_pins_kept(store: Store, ws: str, table: str, family: str | None, source: Mapping[str, Any]) -> None:
+    """Before a gone copy's delete: a pin form whose pins' copy holds rows now, copied since the walk judged it (the
+    judging walk's checkpoint is kept across runs), is never deleted, as only its row lets default's hard delete
+    find those pins: PinsKept."""
+    if family == 'feedback_forms' and _pins_kept(store, ws, table, source):
+        raise PinsKept
+
```

## Red

```
_ test_pins_the_deployment_still_holds_keep_a_pin_form_whatever_the_steps_order _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py:158: in test_pins_the_deployment_still_holds_keep_a_pin_form_whatever_the_steps_order
    _stops_pins_kept(script, deployment)
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py:126: in _stops_pins_kept
    assert (report['status'], report.get('reason'), report.get('gone')) == (
E   AssertionError: assert ('ready', None, None) == ('refused', '...ins_kept': 1})
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_pins_the_deployment_still_holds_keep_a_pin_form_whatever_the_steps_order
============================== 1 failed in 1.00s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_pins_the_deployment_still_holds_keep_a_pin_form_whatever_the_steps_order
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 0.83s ===============================
```

```
============================== 1 passed in 0.89s ===============================
```

## Reasons

- **tests_item**: the test's own assertions, as it names its rule: pins the deployment still holds keep a pin form whatever the steps order.
- **real_path**: the migration copy's own delta-gone step (`scripts/workspaces/migrate_copy.py`: the judging walk, its checkpoints, `gone_verdict` and the pins rule) in M3's delta pass, through the store's real wiring on moto.
- **fails_on_break**: with the fix reverted (the break above), the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
