---
item: 7.567.00
change: exemption e2e live-only abdf71d7a451
proposed_by: voc-mp-d/author
reviewer: voc-eval/248
sha: 724b6aa1f
tree: 2ed38228b94baf5f87e9a23cf73d0ba85d90ea05
---

## Reasons

Agreed. The reason's digest is abdf71d7a451. What changes is the route split's slice B: once M3's cut-over has written its mark,
the API tells the moved default apart (its banner, and the refusals' sentences pointing to it), and M3's resume
checks the release and every function's projects switch before step 7. The mark is written only by M3's cut-over
script on a deployed stack, and the switch is read by the operator's resume, never by a browser. Neither the dev mock
nor any e2e fixture writes a mark (I checked the frontend's mocks and e2e folder), so no browser flow reaches the change
before a real cut-over. The live check is M3's rehearsal on a staged stack, as the reason says: default's banner gone,
another workspace refused and pointed to default, and the resume refusing while a function is off or still updating.
This gap closes only with that live verdict or an owner-approved gap, which is the owner's to give. Below the browser,
the rules are held by the item's unit tests, recorded at 724b6aa1f.
