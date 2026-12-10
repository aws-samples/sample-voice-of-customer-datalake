---
item: 7.544.00
change: kind feature -> fix
proposed_by: voc-mp-i/author
reviewer: voc-eval/248
sha: b1c802826
tree: 921a6ec92b9df2cb4e2ebd4bf61b4f9d8d683d71
---

## Reasons

7.538.00's carry review: every erasure took a re-key secret, though only an erasure by email the boards phase walks re-keys +1s, so link material was made where nothing used it. The fix takes one only when boards.applies; no route, grant or row kind is new and nothing a person sees changes. The two registered pytest are its regression tests, red on da8918afd; the source test pins the restart's identity rule. The erasure job runs in voc-retention, which no e2e reaches.

Agreed. Read against 832269dbc: it fixes 7.538.00's carry finding (every erasure took a re-key secret, though only one the boards phase walks re-keys +1s); its accepted tests go red at their own assertion with the secret taken for every erasure again, and with a restart's identity matched without its source. So fix.
