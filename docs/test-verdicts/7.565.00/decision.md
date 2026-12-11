---
item: 7.565.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-h/author
reviewer: voc-eval/248
sha: cb6287604
tree: f454c098db060c7bcb899c33bcfa5c5ec3e11363
---

## Reasons

No code changes: 7.564.00's log rename gets its CHANGELOG line, and two tests pin what 7.564.00 shipped (the link writers' read names the project, the agents API's PRD check still names the PRD, and the one log line). Both pass before this release too, so no regression test can be red on the build before it; its two tests stay registered as unit.
