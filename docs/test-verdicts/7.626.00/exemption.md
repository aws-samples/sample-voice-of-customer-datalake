---
item: 7.626.00
change: exemption e2e no-user-flow feeb53232fe4
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: 70aceb5cd
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
---

## Reasons

Agreed. 7.626.00 changes no screen and no flow a person can reach. Against 70aceb5cd its changes are the app stores' and the webscraper's ingestors and their shared parts (plugins/_shared/app_reviews_parts.py, app_reviews_utils.py, set_aside_lines.py, app_reviews_android, app_reviews_ios, webscraper), their tests, the docs, the CHANGELOG and the version in each package.json; nothing under frontend/src or the API. Where a collection stops for time, which pages a scraper reads first and how a run's row counts the lines past its cap all run inside the scheduled ingestors, whose only trace a person sees is the run's row text, held by the unit tests registered under 7.626.00. Its live check is the Mac's next pass on b-: an app store run and a webscraper run complete within their time, recorded with live-verdict.

Judged on voc-mp-work's HEAD 70aceb5cd with 7.626.00's first parts applied, unstaged (voc-lead's 17:34).
