---
item: 7.323.00
change: kind feature -> plumbing
proposed_by: voc-mp-i/author
reviewer: 
sha: 
tree: 
---

## Reasons

Behind the projects' switch (off by default; RESOLVE): with it off nothing changes. With it on, two failure paths of part 2b's routes change: a workspace's archive writes its audit row before its delete (a record refused is a 500 with the copies kept), and the settings worker records unreadable workspace tokens as an error to retry instead of reading them as none. No new route, row kind, grant or page; the unit cases pin both (two registered pytest, and 7.320.00's 503 case now pinning the attempt recorded first). As 7.320.00, plumbing.
