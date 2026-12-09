---
item: 7.490.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_first_attempts_put_the_deployment_then_dropped_stops_as_gone_never_as_another_writers[plugin]
digest: e0433bd9b8a179daac9fe01f152bf6a972b53f08307160537a7858d0a0a67134
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 418943abe41baf53e2009c5e060f9aa5ea1e2d12
tree: 1dfa638498d0800f6fb9442287ce94c6e669bf9c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3: a rerun of a delta pass keeps what its earlier attempts recorded putting.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_first_attempts_put_the_deployment_then_dropped_stops_as_gone_never_as_another_writers[plugin]'
```

## Break

7.490.00's fix reverted: its change to `voc-datalake/scripts/workspaces/migrate_copy.py` (commit bb5bbf586) applied in reverse, every hunk, so a rerun of a delta pass records only its own attempt's puts again. In my scratch tree at train 33's frozen sha (418943abe) with the landing fix staged (tree 1dfa6384, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 6c504dbd4..5c764b147 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -802,43 +802,18 @@ def migration_digests(rows: Sequence[Mapping[str, Any]], single: str | None = No
     """Every keyed digest the migration recorded writing to default, by family (a plugin; the design tools,
     ``DESIGN_TOOLS``; the Radar Exa key, ``RADAR_EXA``), from a step's records (``_step_rows``): M2's and every delta
     pass's, done or not, so a later freeze knows an earlier freeze's puts (each pass records what it will put,
-    ``targets``, before it puts it, and keeps what an earlier attempt of the same pass named, ``put_before``). A
-    one-digest record's ``digest`` is ``single``'s, the step the rows are of (the design tools' when none is named)."""
+    ``targets``, before it puts it). A one-digest record's ``digest`` is ``single``'s, the step the rows are of (the
+    design tools' when none is named)."""
     found: dict[str, set[str]] = {}
     for row in rows:
         for name in ('digests', 'targets'):
             for family, digest in (row.get(name) or {}).items():
                 found.setdefault(str(family), set()).add(str(digest))
-        for family, digests in (row.get(PUT_BEFORE) or {}).items():
-            found.setdefault(str(family), set()).update(str(digest) for digest in digests)
         if row.get('digest'):  # a one-record step's record (the design tools', the Radar Exa key's): one digest
             found.setdefault(single or DESIGN_TOOLS, set()).add(str(row['digest']))
     return {family: frozenset(digests) for family, digests in found.items()}
 
 
-#: A delta pass's record (the plugins'; ``_copy_credential``'s, the design tools' and the Radar Exa key's): every whole
-#: keyed digest an earlier attempt of the same pass named (its ``targets``, its ``digests`` or ``digest``, and its own
-#: ``put_before``), by family, kept by each new write of the record. A rerun of a pass (the same freeze, after a stop)
-#: records what it will put anew; without this, a put of the first attempt that the rerun then failed to replace would
-#: be forgotten, and default holding it would read as another writer's copy (``is_ours``). A plugin's per-key digests
-#: need nothing more: each attempt records what default held before its puts (``prior``).
-PUT_BEFORE: Final = 'put_before'
-
-
-def put_before(row: Mapping[str, Any], single: str | None = None) -> dict[str, list[str]]:
-    """Every whole digest this pass's record ``row`` (as read before its new write) names, by family
-    (``PUT_BEFORE``): its ``targets``, its ``digests`` (the plugins' done record) and its earlier ``put_before``; a
-    credential's one-digest ``digest`` is ``single``'s, the credential's family."""
-    found: dict[str, set[str]] = {str(family): {str(digest) for digest in digests}
-                                  for family, digests in (row.get(PUT_BEFORE) or {}).items()}
-    for name in ('targets', 'digests'):
-        for family, digest in (row.get(name) or {}).items():
-            found.setdefault(str(family), set()).add(str(digest))
-    if single is not None and row.get('digest'):
-        found.setdefault(single, set()).add(str(row['digest']))
-    return {family: sorted(digests) for family, digests in sorted(found.items())}
-
-
 def is_ours(key: bytes, there: Mapping[str, Any], recorded: frozenset[str]) -> bool:
     """Whether default's ``there`` is one of the migration's own writes: its keyed digest under the migration's key is
     one the migration recorded (docs/multi-workspace.md, "whose item it is"; nothing else writes a ``migrating``
@@ -892,8 +867,6 @@ class _PluginPlan:
     prior: dict[str, dict[str, str]] = field(default_factory=dict)
     targets: dict[str, str] = field(default_factory=dict)
     key_targets: dict[str, dict[str, str]] = field(default_factory=dict)
-    #: Every whole digest this pass's record already named (``PUT_BEFORE``): kept by both its writes.
-    put_before: dict[str, list[str]] = field(default_factory=dict)
 
 
 def _judge_plugins(store: Store, ws: str, settings: Mapping[str, Mapping[str, Any]]) -> _PluginPlan:
@@ -915,8 +888,7 @@ def _judge_plugins(store: Store, ws: str, settings: Mapping[str, Mapping[str, An
                        targets={str(name): str(digest) for name, digest in
                                 {**(this_pass.get('digests') or {}), **(this_pass.get('targets') or {})}.items()},
                        key_targets={str(name): dict(digests)
-                                    for name, digests in (this_pass.get('key_targets') or {}).items()},
-                       put_before=put_before(this_pass))
+                                    for name, digests in (this_pass.get('key_targets') or {}).items()})
     strays = sorted(name for name in recorded if not is_valid_plugin_identifier(name))
     if strays:
         raise copier.FamilyDiffers(PLUGINS)  # named by the step: a stray name is never echoed into the report
@@ -1001,8 +973,7 @@ def _migrate_plugins(store: Store, ws: str, settings: Mapping[str, Mapping[str,
         counts['already'] = plan.already
         key = store.migration_key(ws, True)
         digests = {plugin: copier.keyed_digest(key, copier.canonical(values)) for plugin, values in settings.items()}
-        record = {**record_key(ws, PLUGINS_RECORD_SK, store.delta), 'release': m1.checkout_version(),
-                  **({PUT_BEFORE: plan.put_before} if plan.put_before else {})}  # kept by both writes
+        record = {**record_key(ws, PLUGINS_RECORD_SK, store.delta), 'release': m1.checkout_version()}
         if store.delta and plan.put:  # before any put: a later pass knows these puts are the migration's
             store.put_checkpoint({**record, 'done': False, 'at': now().isoformat(), 'prior': plan.prior,
                                   'targets': {**plan.targets, **{plugin: digests[plugin] for plugin in plan.put}},
@@ -1138,13 +1109,10 @@ def _copy_credential(store: Store, ws: str, holder: str, report: Callable[..., d
     def copy() -> None:
         _still_migrating(store, ws)
         digest = copier.keyed_digest(store.migration_key(ws, True), copier.canonical(one.value))
-        # this pass's record as an earlier attempt left it: what it named is kept by both writes (``PUT_BEFORE``)
-        earlier = (store.checkpoint(record_key(ws, one.record_sk, store.delta)) or {}) if store.delta else {}
-        before = put_before(earlier, one.family)
-        record = {**record_key(ws, one.record_sk, store.delta), 'release': m1.checkout_version(),
-                  **({PUT_BEFORE: before} if before else {})}
+        record = {**record_key(ws, one.record_sk, store.delta), 'release': m1.checkout_version()}
         if one.to_write():
             if store.delta:  # before the put: a later pass knows it is the migration's
+                earlier = store.checkpoint(record_key(ws, one.record_sk, store.delta)) or {}
                 store.put_checkpoint({**record, 'done': False, 'targets': {one.family: digest},
                                       **({'digest': earlier['digest']} if earlier.get('digest') else {}),
                                       'at': now().isoformat()}, ())  # a rerun keeps the digest it put before
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_first_attempts_put_the_deployment_then_dropped_stops_as_gone_never_as_another_writers[plugin] _
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py:375: in test_a_first_attempts_put_the_deployment_then_dropped_stops_as_gone_never_as_another_writers
    assert (report.get('reason'), report.get('family')) == ('plugin_settings_gone', 'app_reviews_ios')
E   AssertionError: assert ('plugin_diff..._reviews_ios') == ('plugin_sett..._reviews_ios')
E     
E     At index 0 diff: 'plugin_differs' != 'plugin_settings_gone'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_first_attempts_put_the_deployment_then_dropped_stops_as_gone_never_as_another_writers[plugin]
======================== 6 failed, 54 passed in 19.57s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]

============================== 1 passed in 1.38s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]

============================== 1 passed in 1.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]

============================== 1 passed in 1.41s ===============================
```

## Reasons

The rerun's row still names the first attempt's settings whole (``put_before``), so once the deployment drops the plugin, or one key of its settings (its credential, the list as the first attempt put it), a later freeze stops ``plugin_settings_gone`` and keeps them, never ``plugin_differs`` (another writer's). This case: `plugin`. Real path: M3's delta pass (scripts/workspaces/migrate_copy.py's plugins, design-tools and radar-exa steps) over moto's tables and secrets through the store's real wiring; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as a fix: red with the fix reverted (its own change, every hunk); its breaks written here.
