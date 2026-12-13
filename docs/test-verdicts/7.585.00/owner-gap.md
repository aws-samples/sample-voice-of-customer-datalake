---
item: 7.585.00
change: exemption e2e live-only 58e6c0814593
layer: e2e
approved: 2026-12-12T13:06:00Z
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
---

## Reasons

The owner, 2026-12-12 13:06 UTC: "approve slice C's and 3g3-c's live-only e2e gaps ahead of time, same terms, where an evaluator finds them live-only". voc-eval2 reviewed 7.585.00's e2e live-only exemption (58e6c0814593): after the close an S3 object outside ws/ is refused and kept, which happens only once M3's script writes the cut-over's mark, and no dev mock or e2e spec runs the ingestors or the product-doc extractor. The pre-landing live check showed nothing yet, and could not: the refusal answers only after the mark, which M3's script alone writes while its run --apply stays refused. Its 35 unit tests are accepted, each red on its own break; the live verdict is M3's staged rehearsal.
