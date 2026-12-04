---
item: 7.282.00
change: exemption e2e live-only 8980b2320b09
layer: e2e
approved: 2026-12-03T18:21:00Z
proposed_by: voc-eval/202
reviewer: voc-mp-d/review
sha: 87d34be8c188f8d397b0d05147a96a1058bb0b18
tree: 6b6371141f2b730b2089844d666a887b0a9157f6
---

## Reasons

The owner approved it, in the general delegation of 2026-12-03 18:21 UTC (relayed by the Mac, who named it as covering a reviewed live-only exemption closed by its pre-landing check, as for 7.253.00): "i will leave now, make decision for yourself based on recommendations, i need to leave, do not block any work". It is a general delegation, not an approval naming this gap. The change itself is the owner's answer 2 (an e2e user's chat on the deployment's chat model). The pre-landing live check live-7282 passed on b- on the candidate fc9cd625 (base 1f718b081, 2026-12-04 10:14:30-10:18:04 UTC), whose code is the staged code: an e2e user's chat logged every model call and its usage on the deployment's chat model (Sonnet 5.5, 4 calls) and no "model profile applied" line; the server's sentence streamed once; nothing written; no errors in the window. Its part 2 (a plan step still on Haiku 5.5) was skipped, as no card may be approved in that check: that half rests on the unit tests only until the landed-sha live verdict, which ends this gap.
