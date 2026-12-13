---
item: 7.587.00
change: exemption e2e live-only 3fef77a7d69f
layer: e2e
approved: 2026-12-13T23:39:00Z
proposed_by: voc-mp-e/3g3c
reviewer: voc-eval/248
sha: a4288049e
tree: 9425904db7c41406b52ff2849b592ff293fad37c
---

## Reasons

The owner, 2026-12-13 23:39 UTC: "approve 7.587.00's and 7.588.00's live-only e2e gaps (the voice evidence in its workspace and the erasure's reach into it), same terms". voc-eval reviewed 7.587.00's e2e live-only exemption (3fef77a7d69f): where a workspace's voice session keeps its evidence, the relay's prefix check and the bucket's tag rule run in the relay's live stream, the projects API's S3 writes and S3's lifecycle with -c voicePersonas=true, none of which the dev mock runs. The pre-landing live check showed nothing yet, and could not: no staged stack has run a voice session in a workspace with this build. Its unit tests are accepted, each red on its own break; the live verdict is a voice session in a workspace on a staged stack, and M3's rehearsal on b-.
