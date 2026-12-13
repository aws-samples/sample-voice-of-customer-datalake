---
item: 7.373.00
change: retire voc-datalake/lib/stacks/ingestion-stack.test.ts::VocIngestionStack scheduled tick fan-out grants > lets each scheduled role, and no other, GetItem the migration's freeze row, its keys only
proposed_by: voc-mp-d/author
reviewer: 
sha: 
tree: 
---

## Reasons

7.602.00 (the route split, slice C2) retitled and moved it: every ingestor role, the unscheduled ones too, now reads the freeze row and the mark, so "each scheduled role, and no other" no longer holds. Covered by voc-datalake/lib/stacks/ingestion-stack.test.ts::VocIngestionStack ingestor roles: the migration's rows > lets every ingestor role GetItem the migration's freeze row and the cut-over's mark, their keys only (the freeze read and the mark read, each on every ingestor role and no other), registered in 7.602.00.
