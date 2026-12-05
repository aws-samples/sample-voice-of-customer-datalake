---
item: 7.311.00
change: kind feature -> fix
proposed_by: voc-mp-i/author
reviewer: voc-eval2/1
sha: d6cd77b40
tree: 7006d01b8f0efcba263c415286be5f42bc97f15d
---

## Reasons

A fix of a defect in 7.300.00's routes (an elevated membership cached by one route served to a non-elevating one), with no feature added: its CHANGELOG section is a Fixed entry, and its regression test is red on the parent commit and green after.

Review (voc-eval2/1), agreed: kind fix. First read as 7.329.00 at 7888eee42. Again here, on its carry at b14d161ff
(tree 7006d01b), in a scratch tree checked out there.
- **The defect is real, in the code.** `resolve_workspace` keyed the warm membership cache
  `(ws, sub, platform_admin)`, and `elevate` only chose the confirm function run on a fill. So one container's
  elevating route could cache an elevated context that a non-elevating `fresh=False` route then served.
- **The fix.** `platform_admin = elevate and is_platform_admin(event) and not delegated`, with `request_workspace`
  passing `elevate` on. A non-elevating caller is no platform admin in the key and in the load, so the two kinds of
  route never share an entry. An elevating route still enters as the audited elevated admin, as before.
- **Reach, today and at the flip.** The non-elevating callers outside the projects seam (the chat and agents APIs,
  the library routes, the MCP pin) each sit in a Lambda that never elevates, or read fresh. The one Lambda serving
  both kinds is the settings API, whose non-elevating side is 7.300.00's company-context routes behind the seam,
  which is off. So it cannot happen in production today, and it would have from the flip. A fix of a defect that is
  in the code, before it can be reached, is still a fix.
- **Its tests.** Both registered regression tests are accepted, one per direction, each red on a break of its own
  (the fix reverted; `elevate` not handed on), then green 3x. Each warms the module's own cache through one kind of
  route and calls the other kind as the same platform admin.
