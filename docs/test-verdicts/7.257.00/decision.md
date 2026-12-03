---
item: 7.257.00
change: kind feature -> fix
proposed_by: voc-mp-c/author
reviewer: voc-eval/170
sha: debe38119
tree: ee75f45107857644de10c4f26fd602f28190c274
---

## Reasons

A bug fix in test tooling: the eval harness refused every read of a case's own workspace, because the runner gave the runtime no session membership. The regression test is workspace-member.test.ts's first: red before the fix (plan_lookup of list_source_runs answered 'You are not a member of this workspace'), green with it. Nothing deployed changes.

Agreed. The harness answered every workspace case's reads "not a member", a wrong result in the tool that scores the model; the fix is in `lambda/stream/src/evals/runner.ts` only (with its test), which the deployed bundle from `src/handler.ts` does not reach (as at 7.255.00). The regression test is accepted, red at its own assertion on the code before (no session for any case, so the lookup answers "not a member"), and also red when the membership answers no; green 3/3.
