---
item: 7.548.00
change: kind feature -> fix
proposed_by: voc-mp-i/author
reviewer: 
sha: 
tree: 
---

## Reasons

7.544.00's review (F1): an unlimited erasure by email and one limited to the boards' own source both re-key +1s but were two erasures to the restart's lookup, so a restart switching between them got a new secret and could key a +1's copies apart. The fix reads the boards' own source as unlimited in that lookup. No route, grant or row kind is new and nothing a person sees changes. The registered test is its regression test, red on b1c802826.
