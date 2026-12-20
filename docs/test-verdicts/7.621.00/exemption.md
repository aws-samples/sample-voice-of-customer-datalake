---
item: 7.621.00
change: exemption e2e no-user-flow d472edf302d3
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: 4fc16f564
tree: c39796937b13fbc52240bf0dc0143ca38f218ba5
---

## Reasons

Agreed. 7.621.00's new 400 on a merge's `days` answers only a request no screen or flow of the app can build. I read both senders of a merge and the check:

- The page's merge (pages/ProjectDetail/useProjectData.ts `mergeMut`) sends `contextConfig.days`, the context picker's value that the same page's document generation sends.
- The assistant's approved merge (assistant/approvals/executors.ts `mergeDocuments`) sends `env.days`, the value its approved document generation sends.
- The route checks a merge's window with the same `validate_requested_days` it uses for document generation (api/projects_handler.py), which accepts both values today (pass 8 on b-: a document generated).

So a merge from the app is stored and read as before; the new 400 answers a hand-built request, and the merger's bounded read only a configuration stored before 7.621.00. The route's refusal, the stored window and the bounded read are held at the unit layer by the tests registered under 7.621.00.

Judged on voc-mp-work's HEAD 4fc16f564 with 7.621.00's hand-over applied, unstaged (voc-lead's 21:24).
