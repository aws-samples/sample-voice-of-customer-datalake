---
item: 7.313.00
change: kind feature -> plumbing
proposed_by: voc-mp-i/author
reviewer: voc-eval2/1
sha: f55325f6b
tree: dae0178fbcc7b4c3f49eac9b22cf5d94697199da
---

## Reasons

No behaviour change with the projects' switch off: every route this release touches takes its scope from the projects seam, whose RESOLVE is off unless a deployment turns workspacesNative on (none does yet), so a person sees what they saw before; the deployment's keys, grants and calls are unchanged (the new grants name only ws/{one id}/company-context/design/). Its unit tests turn the seam on to prove the routes ready; there is no screen change for an e2e test to show.

Review (voc-eval2/1), agreed: kind plumbing. First read as 7.318.00 at e34261606. Again here, on its carry at f55325f6b
with the staged tree dae0178f, in a scratch tree equal to it. With the seam off nobody sees a change:
- **The routes and keys.** The design-object routes take `_context_scope`, `DEPLOYMENT` while `RESOLVE` is off, so
  every key is built with `workspace=None`. `design_prefix`, `logo_preview_prefix` and `icons_prefix` are then
  `scoped_object_key(None, X)`, which is `X`, the deployment's prefixes as before. A logo or preview key is still
  accepted only under them. The archive still deletes the deployment's copies.
- **The worker.** It runs in the scope its event names (`event_scope`). The deployment's events name none, so it
  processes them as before, with the deployment's tokens and the logo render.
- **Memory's alignment.** It reads the deployment's company context while `RESOLVE` is off (`_objectives_scope`).
- **The grants.** They are new and scoped to `ws/<one id>/company-context/design/*`. Nothing reaches them with the
  seam off.
- **Its tests.** The 9 registered ones are accepted, each red on a break of its own, then green 3x:
  - a workspace's object keyed under the deployment's prefix (the logo upload, the upload reference, "Use this
    logo");
  - a drafted logo or a reference looked up in another scope;
  - the archive's row update keyed outside the workspace;
  - the worker's collaborators built for the deployment;
  - the refresh's event with no workspace;
  - memory aligned with the deployment's objectives.

  Two of them fail before an assertion, and their records say why:
  - the archive, where the workspace layer refuses the outside key, a second wall;
  - the refresh, a KeyError at its read of the event's `workspace_id`.
- **Its retire record** (`docs/test-verdicts/7.300.00/retire-d3967ec6b86d.md`) is not needed and I did not sign it.
  The 7.300.00 test it names, `test_a_design_object_route_is_refused_by_name_in_a_workspace[...]`, was accepted and
  never rejected, and `review-change --retire` takes a rejected test only. So that entry simply leaves 7.300.00's
  registry entry at the carry, as 7.123.00's did. The refusal it pinned is lifted here, and its isolation is now
  7.318.00's tests'.
