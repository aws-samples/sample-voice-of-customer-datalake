---
item: 7.550.00
change: kind feature -> fix
proposed_by: voc-mp-i/author
reviewer: voc-eval/248
sha: 0dcb4720d
tree: ece0395195383593eb650fd05b7b3442e8bd93dd
---

## Reasons

7.548.00's review: an erasure by email matches the address lower-cased beside the value as typed, but the restart's lookup compared the value's hash as typed, so a restart with other capitals got a new erasure id and secret and could key a +1's copies apart. The fix compares a lower-cased hash kept beside value_hash; one shared rule now says which erasures reach the boards. No route, grant or row kind is new and nothing a person sees changes. The first two registered tests are its regression tests, red on 57444e4aa.

Agreed. Read against 0dcb4720d: it fixes 7.548.00's review finding (a restart with other capitals got a new erasure id and secret); its first two tests go red at their own assertion with the restart hash taken as typed, and the job row's hash stored as typed. So fix.
