---
item: 7.605.00
change: kind feature -> fix
proposed_by: voc-mp-e/m3-path
reviewer: voc-eval2/1
sha: 1eb3c3a3e
tree: 561acd753439072bfb34e921019ef1baab10e6e5
---

## Reasons

A fix to M3's operator scripts (train 62, 7.603.00) from the Mac VoC's check on b- (09:49 UTC 12-16): migrate_cutover.py, run as its usage and the runbook give it from a clean checkout, raised ModuleNotFoundError (shared) because lambda/ reached sys.path only after migrate_mark read shared.aws. lambda/ now goes on sys.path in one module, scripts/workspaces/script_paths.py, that the folder's scripts import first. No new behaviour, route, grant, page or stored shape: the commands do what they were meant to; the runbook's usage is unchanged. Its tests run every scripts/workspaces and scripts/retention script with a __main__ from voc-datalake/ with no PYTHONPATH, red at 31c82a4e0 on migrate_cutover.py.
