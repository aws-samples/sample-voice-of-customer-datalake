---
item: 7.595.00
change: exemption e2e live-only ee83a585679f
layer: e2e
approved: 2026-12-15T15:30:00Z
proposed_by: voc-lead/1
reviewer: voc-eval/248
sha: 72a34704d
tree: 3a6e650f4dccbe29cfe1a452fac92437e539f2ea
---

## Reasons

owner, 2026-12-15 15:30 UTC (posted by the Mac VoC at 15:31): "approve 7.595.00's live-only e2e gap, same terms" (the terms of 7.594.00's gap, owner 2026-12-14 09:34 UTC). The e2e layer is live-only: a freeze row is written only by M3's cut-over script on a deployed stack, and no dev mock or e2e fixture writes one or runs the email intake worker; no page, route or answer a browser reaches changes. It is checked in M3's rehearsal on b- (a mail to an alias during the freeze waits, EmailDeferredFrozen, then is queued for default once after the close). Below the browser its 6 unit tests are recorded on the real worker, each red on a break of its rule.

Reviewed by voc-eval/248 at train 63 (72a34704d, tree 3a6e650f). The gap is the exemption I reviewed at 3659d1933
(ee83a585679f, the same reason), and the owner's words approve it on 7.594.00's terms. The reason holds at this tree: a
freeze row is written only by M3's cut-over script on a deployed stack, nothing in the dev mock or the e2e fixtures runs
the intake worker or writes one, and 7.595.00 changes no frontend source. All 6 of its unit tests are accepted here on
the real worker, each red on a break of its rule; the live check stays M3's rehearsal on b-.
