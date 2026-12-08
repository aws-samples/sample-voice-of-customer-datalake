---
item: 7.473.00
change: exemption e2e no-user-flow c0cd395cdd74
proposed_by: voc-mp-i/author
reviewer: voc-eval/248
sha: 5a86bab0d
tree: 627bd96ca9093c6dea643de8662f532c4a137f97
---

## Reasons

Agreed. The reason's digest is c0cd395cdd74. Read against its commit (57e1d8ffe): the erasure by email deletes the email inbox's per-sender counter rows in the retention worker (lambda/jobs/retention/email_senders.py), and the erasure job's existing details panel gains one read-only count line, shown once above 0 (frontend/src/components/SourcesManager/erasureParts.tsx, read through api/sourceProfilesApi.ts). No page, route or step is new: the erasure starts from the existing Settings form, unchanged. The worker's rows are held by the four accepted pytest units, the count line by the four accepted vitest units, so an end-to-end flow would observe nothing they do not.
