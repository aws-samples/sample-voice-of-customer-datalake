---
item: 7.182.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/88
sha: b8936e74e
tree: 3b498d625de0966832d287b5994e771823a060f4
---

## Reasons

A fix of a bug the owner's Mac check found on a deployment (KB-1 P3): the setup guide never marked Understand or Tenets done although both were approved, and the Tenets step showed its decider as a raw account id. Nothing new is offered: the two steps and the decider line existed; the guide now reads what it should and the routes answer a name beside the id they already answer. The minor bump is for the changed answers and the new IAM grant. It carries its regression tests (unit) and an e2e on the dev mock.
