---
item: 7.198.00
change: kind feature -> fix
proposed_by: voc-mp-d/author
reviewer: voc-eval/101
sha: 7c537f179
tree: 35dc5853f12e837a980be82eac8f4b5942b93c6e
---

## Reasons

7.160.00 is a fix, the cause-level follow-up of 7.150.00: the project gate (shared/project_gate.py require_project_level) decided a deployment admin without reading the project, so a deleted project's board rows still opened votes for an admin and the documents library still linked it. No new behaviour or route: the gate reads META for a deployment admin too and answers the same 404 as for everyone; the project's own delete still reaches a stopped delete. Its proof: on 7.150.00's code 9 of its new cases are red (the gate's 7, the ballots' admin case, the library's); the admin's vote read and close pass there (they pin the clean-up pass it keeps), and the board case cannot run there (it restores a gate step 7.150.00 lacks).

Reviewed again on the carry onto 7.197.00 (7c537f179): the carried lambda and docs change is 96526a894's line for line (262 changed lines), only the release numbers renumbered (7.150.00 to 7.197.00, 7.160.00 to 7.198.00). The gate now makes one projected read of a deployment admin's project's META. The clean-up routes (`for_cleanup`: a vote's status read and close, the board admin's row delete) keep the pass without it. The library's link and the MCP pin drop their own read for the gate's. No route, field or write is added. Its 9 registered cases, and 7.197.00's 6 (whose digests it moved), were re-run here on their behaviour breaks, each red at its own assertion, then green 3/3. So the first review holds.
