---
item: 7.112.00
test: voc-datalake/lambda/shared/test/test_product_source_links.py::TestAPublicPage::test_a_meta_naming_an_ebcdic_charset_leaves_the_page_in_utf_8[cp037]
digest: 5940d8848b6bbe57f073baf5ffd8f2fd9111f1d2f1c69fee93ec9a987e042483
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-p7109-02/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

When a product link's HTML page names an EBCDIC code page (cp037, cp500, cp1140 and the like) in its own `<meta>`,
the page is now left in UTF-8. The declaration was read from ASCII bytes, so a page written in EBCDIC cannot hold
it, and decoding the page as EBCDIC garbled all of it.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_product_source_links.py::TestAPublicPage::test_a_meta_naming_an_ebcdic_charset_leaves_the_page_in_utf_8[cp037]'
```

Every run below is this command, run from the root of a scratch tree: a clone at a7be22d5c with the change's staged
files written into it from the staged blobs (`git show :PATH`). The author's tree was not edited.

## Break

`_meta_charset` tells apart only UTF-16 and UTF-32 again, as in 7.109.01, so a `<meta>` naming cp037 is taken as
the page's charset.

```diff
diff --git a/voc-datalake/lambda/shared/product_source_links.py b/voc-datalake/lambda/shared/product_source_links.py
--- a/voc-datalake/lambda/shared/product_source_links.py
+++ b/voc-datalake/lambda/shared/product_source_links.py
@@ -208,4 +208,4 @@
     parser = _MetaCharset()
     parser.feed(data[:META_PRESCAN_BYTES].decode('latin-1'))
     codec = _text_codec(parser.charset)
-    return parser.charset if codec is not None and _ascii_compatible(codec) else None
+    return None if codec is None or codec.startswith(('utf-16', 'utf-32')) else parser.charset
```

## Red

```
E   AssertionError: assert 'Acme Notes café keeps' in '\x14ÇÈ_%\x9e\x14ÇÁ/À\x9e\x14_ÁÈ/\x80ÄÇ/ÊËÁÈ\x15\x82Äø\x90\x93\x04\x82\x9e\x14ÈÑÈ%Á\x9e Ä_Á\x80+?ÈÁË\x80\x17/_ø\x9b\x8...Ï\x80ÏÇ?\x80/ÈÈÁ>ÀÁÀ\x80/>À\x80ÏÇ/È\x80ÈÇÁ\x80_ÁÁÈÑ>Å\x80Ï/Ë\x80/Â?ÍÈ\x06\x14\x07ø\x9e\x14\x07Â?À`\x9e\x14\x07ÇÈ_%\x9e'
E    +  where '\x14ÇÈ_%\x9e\x14ÇÁ/À\x9e\x14_ÁÈ/\x80ÄÇ/ÊËÁÈ\x15\x82Äø\x90\x93\x04\x82\x9e\x14ÈÑÈ%Á\x9e Ä_Á\x80+?ÈÁË\x80\x17/_ø\x9b\x8...Ï\x80ÏÇ?\x80/ÈÈÁ>ÀÁÀ\x80/>À\x80ÏÇ/È\x80ÈÇÁ\x80_ÁÁÈÑ>Å\x80Ï/Ë\x80/Â?ÍÈ\x06\x14\x07ø\x9e\x14\x07Â?À`\x9e\x14\x07ÇÈ_%\x9e' = Extraction(text='\x14ÇÈ_%\x9e\x14ÇÁ/À\x9e\x14_ÁÈ/\x80ÄÇ/ÊËÁÈ\x15\x82Äø\x90\x93\x04\x82\x9e\x14ÈÑÈ%Á\x9e Ä_Á\x80+?ÈÁË\x...0_ÁÁÈÑ>Å\x80Ï/Ë\x80/Â?ÍÈ\x06\x14\x07ø\x9e\x14\x07Â?À`\x9e\x14\x07ÇÈ_%\x9e', pages=None, truncated=False, method='text').text
E    +    where Extraction(text='\x14ÇÈ_%\x9e\x14ÇÁ/À\x9e\x14_ÁÈ/\x80ÄÇ/ÊËÁÈ\x15\x82Äø\x90\x93\x04\x82\x9e\x14ÈÑÈ%Á\x9e Ä_Á\x80+?ÈÁË\x...0_ÁÁÈÑ>Å\x80Ï/Ë\x80/Â?ÍÈ\x06\x14\x07ø\x9e\x14\x07Â?À`\x9e\x14\x07ÇÈ_%\x9e', pages=None, truncated=False, method='text') = PageReading(extraction=Extraction(text='\x14ÇÈ_%\x9e\x14ÇÁ/À\x9e\x14_ÁÈ/\x80ÄÇ/ÊËÁÈ\x15\x82Äø\x90\x93\x04\x82\x9e\x14È...lse, method='text'), final_url='https://www.example.com/product', title=None, content_type='text/html', size_bytes=610).extraction
E    +      where PageReading(extraction=Extraction(text='\x14ÇÈ_%\x9e\x14ÇÁ/À\x9e\x14_ÁÈ/\x80ÄÇ/ÊËÁÈ\x15\x82Äø\x90\x93\x04\x82\x9e\x14È...lse, method='text'), final_url='https://www.example.com/product', title=None, content_type='text/html', size_bytes=610) = _read(Pages(answers={'https://www.example.com/product': <Response [200]>}, calls=[{'url': 'https://www.example.com/product',...: 'text/html,application/xhtml+xml,application/pdf,text/plain;q=0.9,*/*;q=0.1'}, 'timeout': 20, 'max_bytes': 5242881}]))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_product_source_links.py::TestAPublicPage::test_a_meta_naming_an_ebcdic_charset_leaves_the_page_in_utf_8[cp037]
============================== 1 failed in 0.80s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_product_source_links.py::TestAPublicPage::test_a_meta_naming_an_ebcdic_charset_leaves_the_page_in_utf_8[cp037]
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.66s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

- **Tests the item.** A UTF-8 page with an accented word and `<meta charset="cp037">` is served over the link
  reader. The test asserts the extracted text holds the accented sentence: the page was read as UTF-8.
- **Real path.** The product's link reader runs through `_meta_charset`, `_text_codec` and the extraction. The page
  is served by the test's page double, the network edge.
- **Not a tautology.** The expected sentence is the page's own literal text.
- **Fails on the break.** Decoded as EBCDIC, the text is garbled: line 165.
- **Stable.** Green 3/3 after the restore; no clock, sleep or network.
- **Runs in the gate.** `brief` resolved the parametrized node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.112.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
