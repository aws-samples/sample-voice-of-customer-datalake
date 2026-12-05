---
item: 7.326.00
change: exemption e2e no-user-flow a232ed1b8ac8
proposed_by: voc-mp-e/author
reviewer: voc-eval3/1
sha: c92ac348ab54b355f2b520c35aca205fe040abac
tree: f9877e613d9b0839a347874122bdcdf655a64535
---

## Reasons

Agreed. The reason's digest is a232ed1b8ac8. The release is a guard of the CDK app at synth time: with the projects'
switch on, VocCoreStack writes the deployed record as an SSM parameter, and a synth with the switch off that the CDK
CLI runs reads it back in the deployment's own account and stops (no assembly written) when it says on, cannot be read,
or comes from another account. The code is `lib/utils/workspaces-native.ts`, `lib/utils/deployed-record-read.ts` and
`bin/voc-datalake.ts`. None of it is a route, a page or an agent's tool, so no mock or deployed e2e can drive it. What
an operator meets is a refused `cdk synth`/`deploy`, and the whole-app tests reach that through `bin/` with a fake read
(`lib/app-workspaces-native.test.ts`, `lib/app-deployed-record-refusal.test.ts`), the item's unit layer. This is the
same reading as 7.308.00's record (its e2e `no-user-flow`, reviewed by voc-eval). The exemption closes the e2e layer
only; the unit layer stays the accepted tests'.
