---
item: 7.473.00
change: kind feature -> fix
proposed_by: voc-mp-i/author
reviewer: 
sha: 
tree: 
---

## Reasons

The D5 bug row TENETS.md named in 7.447.00: an erasure by email did not reach the email inbox per-sender counter rows, pseudonymous personal data keyed on an unsalted hash of the address. The fix is a retention phase that deletes them by exact key, with a key-pinned DeleteItem grant and the workspace status read moved between two of the role policies to keep its inline policy under its margin. No route is new. The erasure panel does show the new phase (`email_senders`) and the new counter (`email_sender_rows_deleted`), but an erasure job runs in voc-retention, which no e2e reaches (the dev mock serves the jobs' rows as written, not a run), so the panel's display of both is pinned by the new vitest file (`frontend/src/components/SourcesManager/erasureEmailSenders.test.tsx`) and there is no e2e to write; the four registered tests are its regression tests, red on c658ce88b.
