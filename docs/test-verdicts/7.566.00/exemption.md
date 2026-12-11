---
item: 7.566.00
change: exemption e2e live-only b8619cade074
proposed_by: voc-mp-d/author
reviewer: voc-eval2/1
sha: 724b6aa1f
tree: 2ed38228b94baf5f87e9a23cf73d0ba85d90ea05
---

## Reasons

Agreed. The reason's digest is b8619cade074. What changes is the route split's slice A: after the cut-over's move, a moved
route that names no workspace answers a non-retryable 409 `workspace_required` (Promote, moved even with a header,
answers 409 `moved_into_default`), and a shared route goes on. Every one of those answers needs the cut-over's mark,
which only M3's cut-over script writes, on a deployed stack (its `run --apply` still refused); no dev mock or e2e
fixture writes one, so no browser flow can reach a refusal before a real cut-over, and the web app's own handling of
`workspace_required` is slice E's. So the e2e layer is live-only: the rehearsal on a staged stack after M3's close is
its live check, with the four answers the reason names (no workspace: 409; default's header: into default's keys; a
shared route: goes on; a route that ignores the header: 409 `moved_into_default`). Below the browser, its
43 registered tests drive the split's own placement and each route's own handler, each red at its own
assertion on a break of its rule, then green 3/3, at this train. As for 7.551.00, the layer stays open until that
live verdict is recorded or the owner approves a gap for it (asked through the Mac, voc-lead's 20:15).

Judged on voc-lead's train 51 frozen at 724b6aa1f (tree 2ed38228b), in a scratch tree made equal to that tree.
