---
item: 7.256.00
change: retire voc-datalake/lambda/stream/src/evals/rubric-rules.test.ts::numbers_say_their_window > keeps a window a tool call read, by its days or by its default (30 with none)
proposed_by: voc-mp-e/author
reviewer: voc-eval/193
sha: 799cef20b
tree: 671bd55ff31a88c460262cbfaed846c50e832865
---

## Reasons

Rejected by voc-eval/186 on tests_item only: the title names the tools' default as 30, while the tools' default is DEFAULT_WINDOW_DAYS (14) since 7.266.00 and the test pins it since 7.270.00. The test is the same, under the title "keeps a window a tool call read, by its days or by its default (DEFAULT_WINDOW_DAYS with none)", registered under 7.256.00 in its place; the code and the assertions are unchanged.

Agreed. The entry was rejected (reject-1, voc-eval/186) on tests_item only. The staged diff of rubric-rules.test.ts is the two `it(` titles and the two comments above them, no body line, so the test under its new title is the same test, registered under 7.256.00 in its place by voc-mp-e/author and accepted by me on its own break. Its old title leaves the registry with this record.
