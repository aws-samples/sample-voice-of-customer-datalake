---
item: 7.350.00
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/235
sha: 4040f1ff3
tree: 193798f9e6ea8aad4b644ba75d13052c48cdb041
---

## Reasons

Docstrings and test-only changes (train 4's follow-ups for the migration lock's docstrings, and the settings copy's tests' .get reads), plus the versions and the CDK baseline's hashes: nothing a route, page, job or stored row does changes, and no test of a behaviour moves (voc-eval, 18:15).

Agreed. Its product lines are docstrings only (shared/migration_lock.py's `_mark_wanted` and the module's, scripts/workspaces/migrate_copy.py's `PageLockHeld`, now saying the member pass holds the lock for its whole pass), and its tests change only to read a stop report with `.get`, so a break of a settings test's rule fails its assertion rather than raising a KeyError (measured on a652ef660: a blank Radar field refused is red at `test_a_radar_field_that_names_nothing_is_copied_as_a_workspace_would_accept_it[none]`'s own assertion). No statement, route, grant, key or stored datum changes.
