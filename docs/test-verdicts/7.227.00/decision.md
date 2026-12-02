---
item: 7.227.00
change: kind feature -> plumbing
proposed_by: voc-mp-e/author
reviewer: voc-eval/135
sha: 29b53bc5b
tree: fe1b71ecf7928d4223583c067d212d924cfc32a8
---

## Reasons

Phase 3's switch, the fifth part of slice 3h-S8 (docs/multi-workspace.md), its first half (S8-5a), as 7.194.00-7.196.00 and 7.220.00: the job delete, the feedback preview, a persona import and a documents merge take their workspace with the seam's RESOLVE off in every deployment until the flip, so no production behaviour changes; the routes and workers are made ready and proved with the seam on. A plumbing item needs an accepted unit test: the registered tests. Of the first fifteen, nine were red on the unfixed code and three under a mutant of code already correct (voc-lead's two gaps and the product report's Lambda entry: RED-01, RED-02), raw outputs in the author's s85-reds.txt and s85-red-avatar.txt; the other three are the deployment's guards, green by design (the two seam-off cases and the deployment's avatar). Added in review, each red first (s85a-r1-reds.txt): the two merge-gate cases, the estimate scanning nothing, and the import through the real avatar wrapper (19 in all); the cross-workspace delete, among the first fifteen, was reworked in review to prove its name (red with the delete unscoped).

Agreed. The code is d7ba9cf58's in every file the carry changes. `RESOLVE` is off in every deployment, and the deployment's paths take `workspace=None`, the scope they had: the job delete goes through `scoped_calls(table, None)`, the table itself; the deployment's preview cache key is the one used before; and the deployment's persona gets its avatar as before (pinned: red with no avatar). So no production behaviour changes, and plumbing is the right kind. All 19 tests are accepted on this tree on my own breaks, each red at its own assertion, then green 3/3. The three "never refused" tests are recorded on the work doing nothing in a workspace: turning the per-workspace flag off raises NotPerWorkspaceError out of the handler by design, which is no assertion. voc-lead's checks hold:
- no deployment-wide scan in a workspace's preview: red with the workspace's estimate sampling the index;
- no image call and no ws/{ws}/avatars write in a workspace: red with the skip off, in both the persona test and the import through the real wrapper;
- the moved 7.220.00 tests still assert what they did. Their functions' source is unchanged at the base and staged, but two call the moved `nothing_changes` (the old `_nothing_changes`, the same body by ast). All 14 are re-recorded on their own breaks.
