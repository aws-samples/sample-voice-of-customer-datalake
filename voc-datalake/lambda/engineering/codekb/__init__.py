"""The code knowledge base (voc-kb/1): one SQLite file per commit of a connection's repository.

The deterministic half lives here: the schema and its defensive reader (``schema``, ``query``), the limits and the
language list (``limits``, ``languages``), the text mask (``text``) and the indexer (``index``). Only
``codekb/index/parse.py`` (through ``codekb/index/grammars.py``) and the images' ``/opt/voc/kb.py`` import the
tree-sitter binding; everything else is the standard library, so the reader runs anywhere Python 3.11+ does.
"""
