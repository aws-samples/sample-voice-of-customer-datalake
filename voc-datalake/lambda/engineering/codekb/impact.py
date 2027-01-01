"""A change's impact, read from an opened KB (``query.open_kb``): the packages holding the changed paths and every
package that depends on one of them (``knowledge/package_graph.py``'s ``impacted``).

The edges are the KB's own: each resolved import between files of two packages (``imports.resolved_file_id``; tier 1
languages: approximate, as every call and import of the KB), and the packages' declared dependencies the build read
from their manifests (``meta.package_edges``, a JSON list of ``[src, dst]`` pairs). The file is untrusted, so both
are bounded and checked here: at most ``package_graph.MAX_EDGES`` pairs of each kind, the meta value at most
``MAX_EDGES_JSON`` characters, every pair two package paths the KB lists; anything else is no edge. At most
``limits.MAX_IMPACT_PACKAGES`` packages are read; a read cut by that cap or by an edge cap says so (``truncated``), as
its paths past the cut may then be held by the wrong package. A changed path the KB does not list (a new file) is held
by the deepest package directory above it.
"""
from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable, Mapping
from typing import Any, Final

from engineering.codekb import limits
from engineering.knowledge.package_graph import DECLARED, IMPORTS, MAX_EDGES, Edge, holder, impacted

#: The longest ``meta.package_edges`` read: ``MAX_EDGES`` pairs of two 200-character paths and their punctuation.
MAX_EDGES_JSON: Final = MAX_EDGES * 410
_IMPORT_EDGES: Final = ('SELECT DISTINCT pf.path, pt.path FROM imports i JOIN files f ON f.id = i.file_id '
                        'JOIN files t ON t.id = i.resolved_file_id JOIN packages pf ON pf.id = f.package_id '
                        'JOIN packages pt ON pt.id = t.package_id WHERE pf.id != pt.id ORDER BY 1, 2 LIMIT ?')


def _declared(conn: sqlite3.Connection, packages: frozenset[str]) -> tuple[list[Edge], bool]:
    """The declared edges between listed packages, and whether the pairs were cut at ``MAX_EDGES``."""
    row = conn.execute("SELECT length(value), value FROM meta WHERE key = 'package_edges'").fetchone()
    if row is None or row[0] is None or row[0] > MAX_EDGES_JSON:
        return [], False
    try:
        pairs = json.loads(row[1])
    except (ValueError, RecursionError):
        return [], False
    if not isinstance(pairs, list):
        return [], False
    return [Edge(pair[0], pair[1], DECLARED) for pair in pairs[:MAX_EDGES]
            if isinstance(pair, list) and len(pair) == 2 and pair[0] in packages and pair[1] in packages
            and pair[0] != pair[1]], len(pairs) > MAX_EDGES


def edges(conn: sqlite3.Connection) -> tuple[frozenset[str], list[Edge], bool]:
    """The KB's package paths, its import and declared edges between them, and whether a cap cut any of them."""
    listed = [str(path) for (path,) in conn.execute('SELECT path FROM packages ORDER BY path LIMIT ?',
                                                     (limits.MAX_IMPACT_PACKAGES + 1,))]
    packages = frozenset(listed[:limits.MAX_IMPACT_PACKAGES])
    imported = [Edge(str(src), str(dst), IMPORTS) for src, dst in conn.execute(_IMPORT_EDGES, (MAX_EDGES + 1,))]
    declared, declared_cut = _declared(conn, packages)
    truncated = len(listed) > limits.MAX_IMPACT_PACKAGES or len(imported) > MAX_EDGES or declared_cut
    return packages, imported[:MAX_EDGES] + declared, truncated


def change_impact(conn: sqlite3.Connection, paths: Iterable[object], kb: Mapping[str, Any]) -> dict[str, Any]:
    """The packages ``paths`` reach (each with the package it was reached through, the edge's kind and its depth),
    at most ``limits.MAX_CHANGED_PATHS`` paths read; ``kb``: the reader's ``{commit, built_at, partial}``."""
    wanted = [path for path in paths if isinstance(path, str) and 0 < len(path) <= 4096][:limits.MAX_CHANGED_PATHS]
    packages, graph, truncated = edges(conn)
    held = dict(conn.execute('SELECT f.path, p.path FROM files f JOIN packages p ON p.id = f.package_id '
                             'WHERE f.path IN (SELECT value FROM json_each(?))', (json.dumps(wanted),)))
    changed = {str(held[path]) if path in held else holder(path, packages) for path in wanted}
    reached = impacted(changed, graph)
    return {'changed_packages': sorted(changed),
            'impacted': [{'package': r.package, 'via': r.via, 'edge': r.reason, 'depth': r.depth}
                         for r in reached if r.depth > 0],
            'edges': {'imports': sum(edge.reason == IMPORTS for edge in graph),
                      'manifest': sum(edge.reason == DECLARED for edge in graph)},
            'approximate': True, 'truncated': truncated, 'kb': dict(kb)}
