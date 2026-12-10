---
item: 7.548.00
change: exemption e2e no-user-flow 96d0ad9d7b25
proposed_by: voc-mp-i/author
reviewer: voc-eval3/1
sha: 3fe4e1720de8947fbb9c07bf874800616e50cb44
tree: ce6e795515e61a649f60569b83625ee5d3213a41
---

## Reasons

Agreed. The reason's digest is 96d0ad9d7b25. Read against 3fe4e1720: the change is the erasure route's choice of a restart's erasure id from the job rows (api/settings_handler.py _continued_erasure: the boards' own source counted as unlimited). The Settings erasure form and its answer are unchanged; the id was already in the job view. No browser flow can tell the two identities apart. Held at the unit layer by its registered route test over moto, red with the fix reverted.
