---
item: 7.204.00
change: exemption e2e no-user-flow 6833ef39e3c1
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: 6f7c469d0
tree: 645effe98bb20bc8fd5d8c0c363f8be873334de4
---

## Reasons

Agreed for the e2e layer. `scripts/retention/redrive_csv_links.py` is an operator's script, run by hand with a named
AWS profile. It has no route, schedule, page or UI, so there is no user flow for a Playwright test to drive, and the
dev mock has no processing queue or DLQ to hold its messages. The release adds nothing a person reaches in the app.

I checked the reason's second claim in a scratch tree at 04458a09a (the author's committed tree). The processor's
link writes moved into `shared/csv_links.py`, and the processor's link tests pass there, each file alone:
- test_csv_link_batches (11);
- test_linked_files_cap (3);
- test_reupload_file_links (4).

One correction to the reason's wording, which the unit layer's verdicts carry: "its whole path is driven by the
sixteen registered unit tests" is true of what they run, not of what they all pin. Two of the sixteen are rejected
(reject-1 files beside this one): the owner's typed confirmation, and the dry run's "writes nothing" beyond links and
audit rows. That is the unit layer's gap, to be fixed by those tests; it does not make an e2e layer possible here.

Reviewed again by voc-eval2/1 on 6f7c469d0. The redrive (first 04458a09a, as 7.205.00) and its test fix (46218482d)
are carried together onto 7.203.00 as 7.204.00 and 7.205.00. The script and `shared/csv_links.py` differ from those
commits only in the version number in a comment, and the reason is the same text (its hash above is unchanged). The
two rejected tests are fixed in this landing and accepted here, with a new dry-run test for an inactive workspace, so
the unit layer now pins what the reason says. In a scratch tree at 6f7c469d0 whose `voc-datalake/lambda` and
`voc-datalake/scripts` equal the staged tree, the processor's link tests pass again, each file alone:
- test_csv_link_batches (11);
- test_linked_files_cap (3);
- test_reupload_file_links (4).

The e2e exemption stands on the same ground: an operator's script, with no user flow.
