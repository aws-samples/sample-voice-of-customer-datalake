---
item: 7.587.00
change: exemption e2e live-only 3fef77a7d69f
proposed_by: voc-lead
reviewer: voc-eval/248
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
---

## Reasons

Agreed. The reason's digest is 3fef77a7d69f. 7.587.00 (the voice key move) puts a workspace's voice session's evidence and transcript parts under its workspace's prefix, tagged for the scratch expiry, read and deleted only at the row's own place. All of it is S3-side (the relay's writes, the projects API's evidence, the transcript job, the bucket's lifecycle and policy, the export and the hard delete). I checked the frontend's sources, mocks and e2e specs: `mock-voice.js` models no storage, no spec covers voice, and a person sees nothing different. So no browser flow reaches the change. Its 11 pytest and 22 vitest are recorded at this sha, each red at its own assertion. The live check is a voice session in a workspace on a staged stack (and
M3's rehearsal for the erasure); this gap closes only with that live verdict or an owner-approved gap. The owner's
2026-12-12 13:06 advance approval covers slice C's and 3g3-c's gaps, not this item (the owner's "Fix it first"), so its
gap is the owner's to approve.

Pre-judged on voc-mp-g's patches on ad7ff392c (d2aec24a, 3eaad675; voc-lead.md 11:39 and 14:42); judged at ad1817090, staged tree 87e705c5.
