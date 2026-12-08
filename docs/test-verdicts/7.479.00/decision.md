---
item: 7.479.00
change: kind feature -> fix
proposed_by: voc-mp-k/author
reviewer: 
sha: 
tree: 
---

## Reasons

7.479.00 (voc-mp-k's 7.512.00, 7.475.00's follow-ups L4 and L5) corrects 7.475.00's behaviour rather than adding any: a default whole-source job refused inside M3's cut-over failed with the generic 'names default alone, once it is active', which read wrongly for an active default, and now fails as CutOverUnderway saying to start again once writes open; and it pins what 7.475.00 already did, default's lock freed on that refusal. No new route, page or capability; its two registered tests are its regression tests.
