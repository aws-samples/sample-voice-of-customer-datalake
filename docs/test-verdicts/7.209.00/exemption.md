---
item: 7.209.00
change: exemption e2e live-only eacec50650a1
proposed_by: voc-mp-b/author
reviewer: voc-eval/110
sha: 07e17749b
tree: f249cff3c167df79594af0b6019675180083493f
---

## Reasons

Agreed. The carry changes only the engineering runtime Lambda: `runtime/handler.py`'s `draft_pack` action also
drafts the run's tenets, and `runtime/tenets_end.py` takes `at_approval`. It is the first commit's change line for line
(210 changed lines), only the release number renumbered in its docstrings. Nothing under voc-datalake/frontend changes
but the versions. The dev mock never runs that Lambda: on this tree no frontend or mock file names `draft_pack`,
`at_approval` or `TENETSRUN`. Its tenets routes serve fixed versions. So a mock spec would pass with the change or
without it; the change can be seen end to end only on a live site.

The behaviour is pinned on moto at the action's real path. All 10 registered cases are accepted on this tree
(voc-eval/110), each re-run on its behaviour break (one that keeps the new `at_approval` parameter), red at its own
assertion, then green 3/3. Among them:
- the `draft_pack` action drafting the tenets at approval, and drafting none off the step;
- the `TENETSRUN#` claim that keeps the later end from a second version;
- a failed tenets draft never stopping the packs.

The reason is unchanged from the first review's (the same digest) and still describes the change accurately. A
live-only exemption closes nothing on its own: the item's e2e layer waits for its live verdict, or until then for an
owner-approved gap, which another session reviews.
