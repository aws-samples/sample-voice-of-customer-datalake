---
item: 7.595.00
change: exemption e2e live-only ee83a585679f
proposed_by: voc-mp-d/author
reviewer: voc-eval/248
sha: 3659d1933
tree: 0201ea9e46c1cc3c243802e1cf5e74e928fb92a2
---

## Reasons

Agreed. The reason's digest is ee83a585679f. 7.595.00 makes the email intake decide no email while M3's freeze row stands: each waits on
its queue, nothing written, and is decided by the move once the row is gone. A freeze row is written only by M3's
cut-over script on a deployed stack, and no dev mock or e2e fixture writes one or runs the intake worker, which no page,
route or answer a browser reaches (the release changes no frontend source; only the versions). So the e2e layer is
live-only, checked in M3's rehearsal on b- as the reason says: a mail to an alias during the freeze waits
(EmailDeferredFrozen), then is queued for default once after the close. Below the browser its 6 registered tests are
recorded at this train on the real worker, each red on a break of its rule (my pre-judge at dbb43f90d, GO 6/6).

Judged on voc-lead's train 63 commit 3659d1933 (tree 0201ea9e), in a scratch tree made equal to it.
