"""The indexer: a checkout's files → parse (tree-sitter) → resolve → tests → clusters → one ``voc-kb/1`` file.

``build.build(repo, out, meta)`` is the entry point (``/opt/voc/kb.py index`` in an image, run as ``code`` with no
network). Only ``grammars.py`` and ``parse.py`` touch the native binding.
"""
