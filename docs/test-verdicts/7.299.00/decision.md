---
item: 7.299.00
change: kind feature -> plumbing
proposed_by: voc-mp-g/author
reviewer: voc-eval/224
sha: dd26f0997
tree: 7074298da0ee89a685a12e7d67b30ccecf572f77
---

## Reasons

With the projects' switch off, no behaviour anyone sees changes (with it on, a workspace prototype's delete removes its own HTML object, the switch's purpose): RESOLVE is off on every deployment not built with -c workspacesNative=true (7.294.00), so a document's delete acts on the deployment's rows and objects exactly as before (the deletes suite's seam-off cases pin it); the slice lifts a prototype's refusal behind the switch and scopes its object delete, as 7.126.00 did a document's.

Agreed, as the record now reads. With the switch off a delete is the deployment's as before; with it on, a workspace prototype's delete removes its own row and `ws/{ws}/` object, the switch's purpose and no new flow. The registered test is red at its own assertion with the object delete in the deployment's scope (the workspace's object kept, the deployment's of the same ids removed), and the refusal it replaces leaves through 7.126.00's reviewed retire.
