---
item: 7.617.00
test: voc-datalake/lambda/shared/test/test_agents_on.py::test_nothing_here_ever_deletes_a_row
digest: c89ed3ab9b631e3976a0fbfeca13cdf97c826b713adb0723cc4f580ab8e49f49
verdict: REJECT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: false
  real_path: false
  fails_on_break: false
  not_tautology: false
  stable_3x: false
  runs_in_gate: false
---

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_agents_on.py::test_nothing_here_ever_deletes_a_row
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2 and W1a applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Reasons

1. **The test no longer exists under this id.** On voc-mp-work (243444ff4 with 7.617.00's hand-overs applied,
   unstaged), W1's W6a (voc-mp-g's 12-19 14:08) renames it: `test_agents_on.py` holds
   `test_the_heartbeats_calls_never_delete_a_row` in its place, so nothing runs under this id and every check is false.
2. **Why it was renamed, not dropped:** W6a's workspace hard delete now removes a workspace's own `AGENTS_ON` row, so
   "nothing here ever deletes a row" stopped being true of the module. The rule the test pinned, that the heartbeat's
   own calls never delete (the memory and agents roles' "never a delete" pin, voc-lead's 11:46), is held by the new id,
   registered under 7.617.00 and recorded on its own break.
3. **For voc-lead:** this id is left for `review-change --retire` (voc-lead's 14:11), as the gate has no rename.
   Its earlier record (pytest-229f1de7b78a.md, voc-eval2/1) stands as it was.
