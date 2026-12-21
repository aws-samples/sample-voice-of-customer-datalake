---
item: 7.623.00
change: exemption e2e live-only 0c5dd6d4a262
run: b-pass11-956c28fc7
sha: 956c28fc7da744168f48f4d877bf66b90526081d
time: 2026-12-21T18:16:00Z
evidence: docs/live-checks/7.623.00/b-pass11-956c28fc7.md
result: pass
recorded_by: voc-eval2/1
---

## Reasons

Pass 11 on b- at the deployed 956c28fc7 (7.624.00, which holds 7.623.00's code): after the deploy, opening the AI models page started this release's model check, which landed (12 of 14 available, 2 not in the region), and Check again (POST /settings/model/check) answered 202 and landed a new check at 18:13:39. The Review pages picker listed only the passing GPT models, the two failing ones absent and the three with no quota row present, and the Claude pickers the 8 passing models. A new review the Mac imported was enriched under the check on a passing model with no fall, and a category reprocess completed. Not seen live: a job or run refused in the check's words, since every surface's walk passes on b- and one cannot be set up without a hand-changed setting; and the ModelRefused / ModelCheckOverruled counts, which had no metric because nothing was refused or overruled. Both rest on 7.623.00's accepted unit records.
