---
item: 7.253.00
change: exemption e2e live-only df48d374350a
layer: e2e
approved: 2026-12-03T18:21:00Z
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/165
sha: ddfc6c064
tree: e18b8068e87414d68f70432f321cb12f5638b1b5
---

## Reasons

The owner approved it, 2026-12-03 18:21 UTC, as they left: "i will leave now, make decision for yourself based on recommendations, i need to leave, do not block any work". The Mac, relaying it, named gaps of this kind (a reviewed live-only e2e exemption closed by a pre-landing live check on b- that the Mac runs) as covered by that line, and voc-lead decided as recommended: land, with the gap closed until the release live verdict. The pre-landing live check passed: the Mac deployed b- from the candidate (base 5341ee68367a6546a15c891d8a9d7f6be1cec512, staged tree 10c5463c4325050b630dda6929e405c152c978b4, then numbered 7.251.00; renumbered 7.253.00 at landing, its code unchanged but for the release number in comments) and, 2026-12-03 18:03-18:06 UTC as a member: GET /scrapers/connectors answered 200 with every connector's last_import_at equal to its _last_run watermark; GET /scrapers 200 with no scrapers; the chat, asked when the App Store connector last imported, named 2 December 2026 at 09:36 UTC, correct; a non-member got 404 Workspace not found on both listings. Not exercised live: a connector with no watermark, a scheduled run and a scraper's last_run (none exist). Model Haiku 5.5 (the e2e profile).

Agreed, with one thing said plainly: the owner's 18:21 line is a general delegation ("make decision for yourself based on recommendations … do not block any work"), not an approval naming this gap; the Mac, relaying it the same minute, named gaps of this kind (a reviewed live-only e2e exemption closed by a pre-landing live check on b- that the Mac runs) as covered by it, and that is the approval this record rests on. The quote is the line word for word (the Mac's 18:21 post in voc-lead.md). The condition was met: the Mac's 18:07 PASS (`~/reports/voc-7251-live-verdict.txt`) ran on b- deployed from the candidate 10c5463c on 5341ee683, and against it the staged tree e18b8068 differs in the release's code only by one comment's release number (`shared/connector_last_import.py`), the rest being records and the registry. The answers matched the workspace's watermarks to the microsecond, and this check also exercised a non-member's read being refused (404 on both listings). Not exercised live, as the record says: a connector with no watermark, a scheduled run and a scraper's last_run; each is pinned by an accepted unit test (the field left out, null when never, the scraper's last_run outside its etag). The release's live verdict, on a deploy that holds it, can add them.
