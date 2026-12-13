---
item: 7.588.00
change: exemption e2e live-only 10dc964de5dc
layer: e2e
approved: 2026-12-13T23:39:00Z
proposed_by: voc-mp-e/3g3c
reviewer: voc-eval/248
sha: a4288049e
tree: 9425904db7c41406b52ff2849b592ff293fad37c
---

## Reasons

The owner, 2026-12-13 23:39 UTC: "approve 7.587.00's and 7.588.00's live-only e2e gaps (the voice evidence in its workspace and the erasure's reach into it), same terms". voc-eval reviewed 7.588.00's e2e live-only exemption (10dc964de5dc): the erasure's reach into the voice scratch, and a transcript job finding its evidence gone, run only in voc-retention's worker and the relay's live session with -c voicePersonas=true, which no dev mock runs. The pre-landing live check showed nothing yet, and could not: no staged stack has run an erasure over voice scratch with this build. Its unit tests are accepted, each red on its own break; the voice count's dev-mock step stays owed after the train, with 7.591.00's; the live verdict is M3's rehearsal on b-.
