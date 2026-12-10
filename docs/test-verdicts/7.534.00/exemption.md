---
item: 7.534.00
change: exemption e2e no-user-flow ff53c74274b6
proposed_by: voc-mp-e/m3
reviewer: voc-eval3/1
sha: b00a9ee685589fdf05ad165fd31be13e3a74c596
tree: 529f652d9b572359259105d12d7c2a484ba15ca2
---

## Reasons

Agreed. The reason's digest is ff53c74274b6. Read against b00a9ee68: the alarm at the hold's end is an operator's script step (scripts/workspaces/migrate_hold_alarm.py, a one-time EventBridge Scheduler entry), a scheduled check of the retention worker (migration_hold.py check_hold) and an alarm (shared/ops_alerts.py); no page, route or control changes. No deployment the e2e suites run against (the dev mock, the live site) has a cut-over's freeze, mark or hold, and none gets one: M3's run --apply and resume --apply stay refused from the command line. Every rule is held at the unit layer over moto and by the CDK synth, each red on a break of its own (30 of 30 pytest, 4 of 4 CDK).
