---
item: 7.233.00
change: kind feature -> fix
proposed_by: voc-mp-d/author
reviewer: voc-eval/141
sha: 4554281b7
tree: 384e63114e3e9f45438a7bcb01c8819bb9ca853c
---

## Reasons

A bug fix: in a workspace the assistant's search_feedback and get_source_run read the deployment's keys, so they missed the workspace's own feedback and runs (get_source_run answered never_run for a started import). The release changes no feature: it makes the two reads read the rows the processor and the routes already write, and only for a verified member. Its regression tests are red on the unfixed reads (the date scan and by-id lookup, the source run read, both tools, the chat and plan-step scopes).

Agreed. In a workspace the two tools read the deployment's partitions, so they answered from the wrong rows: they missed the workspace's own feedback and runs, and, for anyone naming a workspace, they read the deployment's. The release makes them read the rows the processor and the routes already write, and only for a verified member. It adds no capability: the refusal is the check the read always needed. On the code before (HEAD's six read and scope files in a scratch tree, the new modules kept so the tests import), 16 of the stream suite's registered tests are red at their own assertions. Among them: a named workspace with no verified member read the deployment's rows instead of being refused, and the date scan, the by-id lookup and the run read asked for the deployment's keys.
