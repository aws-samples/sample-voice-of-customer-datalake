---
item: 7.594.00
change: exemption e2e live-only 946e2c322693
layer: e2e
approved: 2026-12-14T09:34:00Z
proposed_by: voc-lead
reviewer: voc-eval/248
sha: f48e8a99a
tree: f88d9778c1f1d3fed11abf4a2ab49ac054bdbd86
---

## Reasons

The owner, 2026-12-14 09:34 UTC: "approve 7.594.00's live-only e2e gap (the voice scratch's untagged-write deny), same terms". voc-eval2 reviewed 7.594.00's e2e live-only exemption (946e2c322693): the raw bucket's DenyVoiceScratchWithoutItsTag and the tag-outside denies' version tagging are S3 bucket policy statements, which act only in S3 on a deployed stack with -c voicePersonas=true, where the relay and the projects API write the voice scratch; the dev mock has no bucket, relay or policy, and a person sees no difference (the writers tag every object). Its unit tests are accepted, each red on its own break; the live verdict is a voice session in a workspace on a stack running this release (its parts and evidence written, tagged), at M3's rehearsal on b-.
