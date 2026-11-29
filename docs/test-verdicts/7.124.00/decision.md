---
item: 7.124.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: 6f8c7adfb82c29134c6b99b54e996748ae9c4052
tree: fa2e9e6a1d0d019d3671ed7c9e934d9728d1ac39
---

## Reasons

A bug fixed, no new capability: PUT /integrations/webscraper/credentials let a new scraper take a reserved source id that POST /scrapers already refused since 7.109.00; the fix applies the same rule there, with the same words. The S3 part is a pinning test and a CHANGELOG correction only.
