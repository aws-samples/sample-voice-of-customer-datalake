---
item: 7.272.00
change: exemption e2e live-only ee4c6f60c329
run: live-7272-tip
sha: da712ce1030837c855904fa1a7fb1cf3b9aa3fe0
time: 2026-12-04T05:17:35Z
evidence: docs/live-checks/7.272.00/b-live-7272-tip.txt
result: pass
recorded_by: voc-eval/193
---

## Reasons

The exemption's live check, run on b- at the landed release da712ce10: in a workspace that shares the deployment's data, the owner's build request got the server's sentence as the stream's own first message, exactly once, no plan card (so none holding a refused write) and nothing written; the one proposed plan was refused with that sentence and not proposed again. Its part 3b also shows a direct run_agent going to its card from the Agents page in such a workspace (7.272.00's direct agent write fix), not clicked. No Lambda errors, throttles, API 5xx or error log lines in the window.
