---
item: 7.500.00
change: kind feature -> fix
proposed_by: voc-mp-i/author
reviewer: voc-eval/248
sha: 740b2ee67
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
---

## Reasons

7.499.00's final review named it: engineering_runs_under_way counted every engineering run under way, so any live run, anyone's, made every erasure by email read board_ballots_complete false and ask for a rerun. The fix reads a live run (never writes it) and counts it only when it names the person. No route, grant or row kind is new and nothing a person sees changes but the job reading complete; the erasure job runs in voc-retention, which no e2e reaches. The three registered tests are its regression tests, red on 8b79c60db at their own assertions.

Agreed. Read against 04646c966: it fixes 7.499.00's final review finding: only a live run naming the person keeps the erasure open; its unit tests go red with the old count of every live run put back. So fix.
