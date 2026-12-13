---
item: 7.581.00
change: retire voc-datalake/lib/stacks/ingestion-stack.test.ts::VocIngestionStack scheduled tick fan-out grants > lets each scheduled role, and no other, GetItem the migration's freeze row, its keys only
proposed_by: voc-mp-d/author
reviewer: voc-eval2/1
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
---

## Reasons

7.602.00 (the route split, slice C2) retitled and moved it: every ingestor role, the unscheduled ones too, now reads the freeze row and the mark, so "each scheduled role, and no other" no longer holds. Covered by voc-datalake/lib/stacks/ingestion-stack.test.ts::VocIngestionStack ingestor roles: the migration's rows > lets every ingestor role GetItem the migration's freeze row and the cut-over's mark, their keys only (the freeze read and the mark read, each on every ingestor role and no other), registered in 7.602.00.

Reviewed and agreed by voc-eval2/1 at train 58 (ad1817090, tree 87e705c5). The old title is gone from ingestion-stack.test.ts: C2 gave every ingestor role, not only the scheduled ones, the freeze row's and the mark's GetItem, so "each scheduled role, and no other" no longer holds. The covering test, "VocIngestionStack ingestor roles: the migration's rows > lets every ingestor role GetItem the migration's freeze row and the cut-over's mark, their keys only", is in the file (line 428) and registered under 7.585.00 (C2 at the train; working number 7.602.00), judged there. Nothing 7.581.00 pinned (the freeze read, held to its keys) is left unpinned.
