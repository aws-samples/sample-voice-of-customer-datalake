---
item: 7.564.00
change: exemption e2e no-user-flow 8725d19863e0
proposed_by: voc-mp-h
reviewer: voc-eval/248
sha: 36dd9f74d
tree: cf4895b7ce939abe50d5cc610e1efd2a7e0a7352
---

## Reasons

Agreed. The reason's digest is 8725d19863e0. 7.564.00 adds one read of the project before a link POST's intake, so that a request whose project's delete
began after its gate is answered the project's 404 before any person is created. The change shows only in a race between
a link request and its project's own delete, landing between the gate and the intake. No page or e2e fixture can stage
that, and a request a moment later is already answered 404 by the gate, so no browser flow can reach it. Below the
browser, its regression test (`test_participant_links_race.py::test_a_link_route_whose_project_is_fenced_before_its_intake_answers_404_and_creates_no_person`)
drives the real route over moto with the fence landing after the gate. It is red at its own `assert people == []` with
the new read taken out, then green 3/3 (recorded at 36dd9f74d; pre-judged GO on 9e917d9db).

Judged on voc-lead's train 49 at 36dd9f74d, in a scratch tree made equal to that commit.
