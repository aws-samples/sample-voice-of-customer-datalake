---
item: 7.556.00
change: exemption e2e no-user-flow 3e3f8ed69250
proposed_by: voc-mp-g/author
reviewer: voc-eval2/1
sha: 7bbe541a2
tree: 4f6aa2cb36c470314b848f34248af0b4ae202b96
---

## Reasons

Agreed. The reason's digest is 3e3f8ed69250. 7.556.00 moves the feedback widget's beacons from their own gateway request
model to the submission's, with the strict model's refusals kept in the forms Lambda. No page, no step a person takes
and no answer a person reads changes: the widget's beacons are sent and counted exactly as before (they carry no
visible result), and only a hand-made client could send the bodies now refused in the Lambda rather than at the
gateway. So no browser flow can reach the change. Below the browser, its events-route test drives the Lambda's own
handler with the boundary table's bodies, red at its own assertion on a break of its rule, then green 3/3.

Judged on voc-lead's train 47 at 7bbe541a2 (tree 4f6aa2cb3), in a scratch tree made equal to that tree.
