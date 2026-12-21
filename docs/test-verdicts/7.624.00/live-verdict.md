---
item: 7.624.00
change: exemption e2e live-only 81e6fdd59f2e
run: b-pass12-956c28fc7
sha: 956c28fc7da744168f48f4d877bf66b90526081d
time: 2026-12-21T18:29:04Z
evidence: docs/live-checks/7.624.00/b-pass12-956c28fc7.md
result: pass
recorded_by: voc-eval2/1
---

## Reasons

Pass 12 on b- at the deployed 956c28fc7 (7.624.00): a chat in the test workspace ran its search tool and answered, citing the review imported for pass 11. An iOS app store run completed with 14 new reviews stored and enriched, its watermarks unmoved mid-run (18:24:44) and moved at its end (last_run 18:25:29, last_published_at, last_id); a web reviews run completed, its one review queued before the target's last_run was written. The regression walk was clean (the caps refused with nothing saved, readiness, an export, the prototype frame, the phone at 390, page walks 20/20 in both workspaces). Not seen live: the chat's refusal in the model check's words, since no walk fails on b- without a hand-changed setting; and a set-aside or dropped message (IngestSetAside had no metric: nothing was set aside), since b- has no malformed input without made-up bad data. Both rest on 7.624.00's accepted unit records.
