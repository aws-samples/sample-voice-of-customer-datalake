---
item: 7.610.00
change: kind feature -> fix
proposed_by: voc-lead
reviewer: voc-eval2
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
---

## Reasons

7.610.00 fixes the bugs M3 on b- found and the owner's follow-ups (the owner, 12-16, via the Mac VoC: 'fix all of this', 'fix all bugs'): M3's applied run refusing under its own freeze, a retention run's failure log naming no code, M1 not checking voc-projects' TTL (and that check never closing every way out of a freeze), the final go's unpaged reads and a GO not held to them, a failed workspaces read said as 'not an admin', an OAuth consent replacing a grant that moved under the freeze, two refusals said by the wrong name, and main's 7.09.03 port. No new route, page, flow or setting: each change corrects what a shipped path did, with a test red on the code before it. Its CHANGELOG section is Fixed, Changed (wording, a fixture's name, two corrections of released lines) and Tests.
