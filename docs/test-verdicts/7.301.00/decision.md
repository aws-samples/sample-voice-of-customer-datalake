---
item: 7.301.00
change: kind feature -> plumbing
proposed_by: voc-mp-j/author
reviewer: voc-eval2/1
sha: d1d9b550a
tree: 5043985a66c47beb650a4f8e7efbb2b76cb0cada
---

## Reasons

With the projects' switch off, no behaviour change (with it on, a workspace's facilitator opens and scores its own board's votes, the switch's purpose): the facilitator routes take the projects seam, off on every deployment not built with -c workspacesNative=true (7.294.00), so no vote can be opened in a workspace there, and the deployment's votes are read and written by the same keys as before (test_with_the_seam_off_a_header_changes_nothing, test_a_deployment_votes_public_routes_are_as_before). The web app is unchanged; the room-vote panel in a workspace is its own slice (V2, a feature).

Review (voc-eval2/1), agreed: kind plumbing. First read on 8d7e16989 with the author's staged tree 4a37efaa (as
7.299.00). Again here, on the carry at d1d9b550a with the staged tree 50439859, in a scratch tree equal to it. With the
seam off nobody sees a change:
- **The facilitator routes.** `_facilitator_scope` is `project_scope`, `DEPLOYMENT` while `RESOLVE` is off. So the
  open, find, status and close routes use the deployment's keys (`session_key`, `open_row_session_key` and the board
  `PRIORITIZATION` with no workspace), and the project gate gets `workspace=None, membership=None`, as before.
- **The public routes.** A deployment vote has no routing row (only a vote opened in a workspace writes one), so
  `route_vote_id` answers None and the config and submit read the deployment's session and setup, as before.
- **Deletes.** A row's and a project's delete close the deployment's votes, as before.
- **The middleware.** The removed `refuse_a_workspace_middleware` refused only while `RESOLVE` was on.
- **Its tests.** The 9 registered ones are accepted at this carry, each red on its break again here, then green 3x. Two
  cross-workspace cases hold behind two walls each (the scope and the project gate), so their breaks break both.
- **Not behaviour, but load and grants, and written in its CHANGELOG:**
  - every public config and submit now also does one strongly consistent GetItem of `VOTE#{id}`, and a failed read
    answers a 500 where the vote went on before;
  - the ballots role gains a status read on voc-workspaces.

  That is a load change on the room votes' hottest path, worth a line in the load model when the flip comes. It
  changes nothing a person sees.
- **One word in the reason above is out of date:** V2 was dropped (its author found the web app needs no change for
  room votes in a workspace). The kind holds either way.
