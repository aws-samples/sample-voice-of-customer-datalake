---
item: 7.565.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-h/author
reviewer: 
sha: 
tree: 
---

## Reasons

No code changes: 7.564.00's log rename gets its CHANGELOG line, and two tests pin what 7.564.00 shipped (the link writers' read names the project, the agents API's PRD check still names the PRD, and the one log line). Both pass before this release too, so no regression test can be red on the build before it; its two tests stay registered as unit.
