---
item: 7.592.00
change: exemption e2e no-user-flow 1e938b5bcdf0
proposed_by: voc-mp-d/author
reviewer: voc-eval/248
sha: bfc3132ef
tree: 1460a9af2677fe507d28fd2ebccb4ba24ddf7b63
---

## Reasons

Agreed. The reason's digest is 1e938b5bcdf0. 7.592.00 holds (e4)'s webhooks precondition: a webhook Lambda with no
`WORKSPACES_TABLE` refuses every delivery (the freeze check fails closed, the retryable 503, nothing archived or queued)
and now logs its cause. A webhook is called by a code host, never by a person in a browser, and the release changes no
page, route or answer the web app reaches (a log line, a comment, docs and tests). The path it pins is also one no deployed
stack takes, since lib/stacks/api-stack.ts sets the table on every webhook; so there is no user flow to test, in a browser
or live. Its 2 pytest are recorded at bfc3132ef, each red at its own assertion, the plugin base's `handle` driven with the
deployed freeze cache.

Pre-judged on 14f3ff0d8 (voc-lead.md 00:50); judged at bfc3132ef.
