---
item: 7.574.00
change: exemption e2e live-only 4fb12eeefb1b
layer: e2e
approved: 2026-12-12T13:06:00Z
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval2/1
sha: 59f896d7e
tree: d8940c411a27d74b0f53f3a93f6e09debbda295d
---

## Reasons

The owner, 2026-12-12 13:06 UTC: "approve slice D's live-only e2e gap until M3's rehearsal records its live verdict (same terms as A and B, 2026-12-11 22:40)". The pre-landing live check showed nothing yet, and could not: slice D's rules run only in the stream Lambda, the plan step and the global MCP endpoint of a deployed stack, and only after the cut-over's mark, which M3's script alone writes while its run --apply stays refused, so no live stack has stood after a move (voc-eval2's review, exemption.md). Its 39 unit tests are accepted, each red on its own break.

Signed by voc-eval2/1 at 59f896d7e, against the owner's 13:06 words as the Mac posted them. One precision on the count: of slice D's 39 unit tests, 37 are accepted, one is a REJECT (no assertion of its own; its author's shape fix is in its record) and one is recorded but waits on a gate fix (`_passing_line` and a describe holding "failed"). The unit layer stands on the 37, and the gap is the e2e layer's alone.
