---
item: 7.604.00
change: kind feature -> fix
proposed_by: voc-lead
reviewer: voc-eval/248
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
---

## Reasons

7.604.00 fixes a D5 bug the owner named (12-15, (d)): the processor's idempotency record kept the whole processed item, the customer's text and its enrichment, for an hour, and a redelivery within that hour could put an erased item back. The release changes no route, page or setting a person or an API caller uses: the record now holds the outcome only, a message queued before an item's removal is refused at write, whatever removed it; after a person's or an item's erasure request a message is refused whenever it was queued (a whole-source erase or a retention window lets a later one through); a message whose queued time cannot be read is refused, each new tombstone names the removal's kind, and voc-idempotency's point-in-time recovery is off. Its CHANGELOG section is Fixed only.
