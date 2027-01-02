"""The code knowledge base's caps: every loop of the indexer is bounded by its input or by one of these.

A cap reached is never silent: what it cut is counted in the KB's ``meta.skipped`` (by reason) or its file's
``parse_status``, and a KB that was cut is ``partial``.
"""
from __future__ import annotations

#: Files listed from the checkout (``knowledge/workspaces.py``'s listing cap): past it the build is refused.
MAX_FILES = 200_000
#: A file over this is listed (``too_large``), never parsed.
MAX_FILE_BYTES = 1024 * 1024
#: Bytes parsed in all: files past it are listed ``too_large`` (the total, not the file, was too large).
MAX_TOTAL_BYTES = 2 * 1024 * 1024 * 1024
#: Bytes read to tell a binary file (a NUL in them).
BINARY_SNIFF_BYTES = 8 * 1024
#: Rows past these are not written; the KB is partial.
MAX_SYMBOLS = 2_000_000
MAX_CALLS = 5_000_000
MAX_IMPORTS = 2_000_000
#: The parse of one file, in seconds: past it the file is ``timeout`` (tree-sitter's progress callback).
PARSE_SECONDS = 2.0
#: One build, in seconds: files not reached by then are ``timeout`` and the KB is partial.
BUILD_SECONDS = 45 * 60
#: The KB file itself.
MAX_DB_BYTES = 2 * 1024 * 1024 * 1024
#: What a symbol keeps of the code: a signature and a docstring, redacted and cut, never a body.
MAX_SIGNATURE_CHARS = 400
MAX_DOC_CHARS = 1_000
MAX_NAME_CHARS = 200
MAX_QUALNAME_CHARS = 1_000
MAX_IMPORT_TARGET_CHARS = 500
#: Candidates a call keeps before it is ``ambiguous`` with none chosen.
MAX_CALL_CANDIDATES = 5
#: Modules: about this many lines each (or LOC/400, the larger), never more than MAX_MODULES.
MODULE_TARGET_LINES = 5_000
MAX_MODULES = 400
#: A module's directory prefixes (a mapper's sparse checkout takes at most checkout.MAX_SPARSE_PATHS).
MAX_MODULE_PATHS = 20
#: Rounds of the clustering's local moves, and of its merge and split passes: bounded, whatever the graph.
MAX_CLUSTER_ROUNDS = 20
#: Reads: rows an answer holds, characters a query may have.
MAX_QUERY_CHARS = 200
MAX_SEARCH_LIMIT = 25
MAX_EDGE_LIMIT = 100
MAX_EDGE_DEPTH = 3
MAX_CHANGED_PATHS = 500
#: The packages an impact read takes (codekb/impact.py), at most: past it, or past its edges' cap, it says ``truncated``.
MAX_IMPACT_PACKAGES = 20_000
