---
item: 7.237.00
change: kind feature -> plumbing
proposed_by: voc-mp-e/author
reviewer: voc-eval/145
sha: cf863f02f
tree: 9f0816e9a3b3ec1f07bdce707763b8e956897b28
---

## Reasons

Phase 3's switch, the fifth part of slice 3h-S8 (docs/multi-workspace.md), its second half (S8-5b), as 7.220.00 and 7.227.00: persona generation and research take their workspace with the seam's RESOLVE off in every deployment until the flip, so no production behaviour changes; the routes and workers are made ready and proved with the seam on. A plumbing item needs an accepted unit test: the nineteen registered here (one entry per test function; the route cases' [generate] entries stand for both routes). The first thirteen were red on the unfixed code, eleven of them also with only the refusal lifted, so the wrong reads themselves show (the author's s85b-reds.txt); the four registered in review (the no-memory rule for personas and research, every store of a generation and every step of a run scoped) were red on the unfixed code too; the eighteenth, a workspace project deleted during the model calls, was red under its mutants (its [True] entry kills the writable check's and the replace sweep's; its [False] leg, the same function, the failed save's sweep); the nineteenth, the avatar step stopping before any avatar in a workspace, was red with that early return removed (s85b-r1-reds.txt). The guards green by design (the outsiders' 404s, the seam-off and the deployment's cases) are not among them.

Agreed. With the seam's RESOLVE off in every deployment until the flip, every threaded call is handed the deployment's scope (None), so no production behaviour changes; what the release changes is proved with the seam on, in the workspace suites. On the code before (HEAD's seven product files), all nineteen registered tests are red. Nine of them sit in a test file that cannot be collected alone yet, an author fix recorded in my notes; that is about the tests' evidence, not the kind.
