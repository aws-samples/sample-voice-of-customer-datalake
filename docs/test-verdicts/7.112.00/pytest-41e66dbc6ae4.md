---
item: 7.112.00
test: voc-datalake/lambda/shared/test/test_product_source_links.py::TestAPublicPage::test_a_meta_naming_an_ebcdic_charset_leaves_the_page_in_utf_8[cp037]
digest: dd9a662f7cfd32b59b2ea887e087b82833b10708a8b7fd2b6919d87fb3754812
verdict: ACCEPT
evaluator: voc-eval/3
author: voc-p7109-02/author
sha: a7be22d5c6c5269039f3ce2455c872845e186c19
tree: 2f561aaf65887edd3c472843d96a770db0192ccc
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
@@ -205,4 +205,4 @@
     parser = _MetaCharset()
     parser.feed(data[:META_PRESCAN_BYTES].decode('latin-1'))
     codec = _text_codec(parser.charset)
-    return parser.charset if codec is not None and _ascii_compatible(codec) else None
+    return None if codec is None or codec.startswith(('utf-16', 'utf-32')) else parser.charset
```

## Red

The page is decoded as EBCDIC; its text is garbled (cut here):

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_source_links.py F           [100%]
_ TestAPublicPage.test_a_meta_naming_an_ebcdic_charset_leaves_the_page_in_utf_8[cp037] _
voc-datalake/lambda/shared/test/test_product_source_links.py:165: in test_a_meta_naming_an_ebcdic_charset_leaves_the_page_in_utf_8
E   AssertionError: assert 'Acme Notes café keeps' in '\x14ÇÈ_%\x9e\x14ÇÁ/À\x9e\x14_ÁÈ/\x80ÄÇ/ÊËÁÈ\x15\x82Äø\x90\x93\x04\x82\x9e\x14ÈÑÈ%Á\x9e Ä_Á\x80+?ÈÁË\x80\x17/_ø\x9b\x8...'
FAILED voc-datalake/lambda/shared/test/test_product_source_links.py::TestAPublicPage::test_a_meta_naming_an_ebcdic_charset_leaves_the_page_in_utf_8[cp037]
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `product_source_links.py` was copied back and `cmp` showed it byte-identical to the staged blob:

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_source_links.py .           [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_source_links.py .           [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_source_links.py .           [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

(The one warning is the hypothesis plugin's note about `norecursedirs`, the same on every test of the suite.)

## Reasons

- **Tests the item.** A UTF-8 page with an accented word and `<meta charset="cp037">` is served over the link
  reader. The test asserts the extracted text holds the accented sentence: the page was read as UTF-8.
- **Real path.** The product's link reader runs through `_meta_charset`, `_text_codec` and the extraction. The page
  is served by the test's page double, the network edge.
- **Not a tautology.** The expected sentence is the page's own literal text.
- **Fails on the break.** Decoded as EBCDIC, the text is garbled: line 165.
- **Stable.** Green 3/3 after the restore; no clock, sleep or network.
- **Runs in the gate.** `brief` resolved the parametrized node; the file holds no skip or xfail mark.
