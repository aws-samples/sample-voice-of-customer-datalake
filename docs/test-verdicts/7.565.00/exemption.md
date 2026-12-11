---
item: 7.565.00
change: exemption e2e no-user-flow 7bfcceecb881
proposed_by: voc-mp-h
reviewer: voc-eval/248
sha: cb6287604
tree: f454c098db060c7bcb899c33bcfa5c5ec3e11363
---

## Reasons

Agreed. The reason's digest is 7bfcceecb881. 7.565.00 (cb6287604) adds a CHANGELOG line recording 7.564.00's log rename and
a unit test file pinning what a failed read of a deployment project's META says: its one log line, and its 500 for the
agents API's PRD check ("the PRD") and for the participant link writers ("the project"). It changes no production file
under voc-datalake (I checked the commit's file list), so no page, route or answer a person sees changes. The two tests
are recorded at cb6287604: each is red at its own assertion on a break of what it pins (the link writers' read naming no
`what`, the agents API naming the project, the old log line), then green 3/3. Its `feature -> no-behaviour` decision is
reviewed too.

Judged on voc-lead's train 50 at cb6287604, in a scratch tree made equal to that commit.
