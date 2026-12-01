"""Modules: clusters of the source files' import and call graph, not folders. Standard library only, deterministic.

The graph: one node per source file, edges for resolved imports (weight 3), resolved calls between two files
(``1 + log2(calls)``) and neighbours in one directory (0.5, so an isolated file joins its folder's). Then:

1. **Local moves** (Louvain's first phase): each file, in path order, joins the neighbouring cluster with the best
   modularity gain (ties: the cluster first by path), never past twice the target size; at most
   ``limits.MAX_CLUSTER_ROUNDS`` rounds, fewer once nothing moves.
2. **Merges**: a cluster under 0.3 x the target joins the neighbour it shares the most weight with (else the next
   cluster by path in its top-level directory, else its neighbour by path), within twice the target.
3. **Splits**: a cluster over twice the target is cut, in path order, into pieces of about the target; then, while
   there are more than ``limits.MAX_MODULES``, the smallest joins its best neighbour (whatever their size).

The target is ``max(limits.MODULE_TARGET_LINES, lines / limits.MAX_MODULES)``. Modules are numbered ``m0001``… in the
order of their first path, so one commit always gives one result.
"""
from __future__ import annotations

import itertools
import math
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from engineering.codekb import limits


@dataclass(frozen=True)
class Module:
    key: str
    files: tuple[str, ...]
    lines: int
    paths: tuple[str, ...]


def edges_for(files: Sequence[str], imports: Mapping[str, Sequence[str]],
              calls: Mapping[tuple[str, str], int]) -> dict[tuple[str, str], float]:
    """The undirected, weighted edges between ``files`` (sorted pairs)."""
    known = set(files)
    weights: dict[tuple[str, str], float] = defaultdict(float)

    def add(a: str, b: str, weight: float) -> None:
        if a != b and a in known and b in known:
            weights[(a, b) if a < b else (b, a)] += weight
    for source in sorted(imports):
        for target in imports[source]:
            add(source, target, 3.0)
    for (source, target), count in sorted(calls.items()):
        add(source, target, 1.0 + math.log2(max(1, count)))
    by_dir: dict[str, list[str]] = defaultdict(list)
    for path in sorted(known):
        by_dir[path.rsplit('/', 1)[0] if '/' in path else ''].append(path)
    for members in by_dir.values():
        for left, right in itertools.pairwise(members):
            add(left, right, 0.5)
    return dict(weights)


def target_lines(total: int) -> int:
    return max(limits.MODULE_TARGET_LINES, math.ceil(total / limits.MAX_MODULES))


def _local_moves(order: list[str], lines: Mapping[str, int], adjacency: Mapping[str, Mapping[str, float]],
                 cap: int) -> dict[str, int]:
    community = {path: index for index, path in enumerate(order)}
    degree = {path: sum(adjacency[path].values()) for path in order}
    total = sum(degree.values()) or 1.0
    tot: dict[int, float] = {community[path]: degree[path] for path in order}
    size: dict[int, int] = {community[path]: lines[path] for path in order}
    for _round in range(limits.MAX_CLUSTER_ROUNDS):
        moved = False
        for path in order:
            own = community[path]
            tot[own] -= degree[path]
            size[own] -= lines[path]
            links: dict[int, float] = defaultdict(float)
            for neighbour, weight in adjacency[path].items():
                links[community[neighbour]] += weight
            best, best_gain = own, links.get(own, 0.0) - tot[own] * degree[path] / total
            for candidate in sorted(links):
                if candidate == own or size[candidate] + lines[path] > cap:
                    continue
                gain = links[candidate] - tot[candidate] * degree[path] / total
                if gain > best_gain + 1e-12:
                    best, best_gain = candidate, gain
            community[path] = best
            tot[best] += degree[path]
            size[best] += lines[path]
            moved = moved or best != own
        if not moved:
            break
    return community


def _top(path: str) -> str:
    return path.split('/', 1)[0] if '/' in path else ''


#: A key no top directory can be: every group, by its first path.
_ALL = '\0all'


class _Merger:
    """The merge passes over the local moves' groups (``groups``: id -> its sorted paths)."""

    def __init__(self, groups: dict[int, list[str]], lines: Mapping[str, int],
                 adjacency: Mapping[str, Mapping[str, float]]) -> None:
        self.groups = groups
        self.adjacency = adjacency
        self.owner = {path: gid for gid, members in groups.items() for path in members}
        self.sizes = {gid: sum(lines[p] for p in members) for gid, members in groups.items()}
        self.by_top: dict[str, list[int]] = {}

    def index(self) -> None:
        """The groups by top directory and all of them, in path order (once per pass)."""
        self.by_top = {}
        for gid in sorted(self.groups, key=lambda g: self.groups[g][0]):
            self.by_top.setdefault(_top(self.groups[gid][0]), []).append(gid)
            self.by_top.setdefault(_ALL, []).append(gid)

    def join(self, small: int, into: int) -> None:
        for path in self.groups[small]:
            self.owner[path] = into
        self.groups[into] = sorted(self.groups[into] + self.groups.pop(small))
        self.sizes[into] += self.sizes.pop(small)

    def _fits(self, gid: int, other: int, limit: int | None) -> bool:
        return other != gid and other in self.groups and (limit is None or self.sizes[other] + self.sizes[gid] <= limit)

    def neighbour(self, gid: int, limit: int | None) -> int | None:
        """The group ``gid`` shares the most weight with, else one of its top directory, else the next (or the one
        before) by path: within ``limit`` lines together (None: any size)."""
        shared: dict[int, float] = defaultdict(float)
        for path in self.groups[gid]:
            for other_path, weight in self.adjacency[path].items():
                if self.owner[other_path] != gid:
                    shared[self.owner[other_path]] += weight
        fits = [other for other in shared if self._fits(gid, other, limit)]
        if fits:
            return min(fits, key=lambda other: (-shared[other], self.groups[other][0]))
        same_top = [other for other in self.by_top.get(_top(self.groups[gid][0]), []) if self._fits(gid, other, limit)]
        if same_top:
            return same_top[0]
        ordered = [g for g in self.by_top.get(_ALL, []) if g in self.groups]
        place = ordered.index(gid) if gid in ordered else -1
        around = ordered[place + 1:place + 2] + ordered[max(0, place - 1):max(0, place)]
        return next((other for other in around if self._fits(gid, other, limit)), None)

    def merge_small(self, target: int) -> bool:
        """One pass: every group under 0.3 x the target joins a neighbour within twice it. Whether one did."""
        self.index()
        small = sorted((g for g in self.groups if self.sizes[g] < 0.3 * target),
                       key=lambda g: (self.sizes[g], self.groups[g][0]))
        merged = False
        for gid in small:
            if gid not in self.groups or self.sizes[gid] >= 0.3 * target:
                continue
            into = self.neighbour(gid, 2 * target)
            if into is not None:
                self.join(gid, into)
                merged = True
        return merged

    def cap_count(self) -> None:
        """While there are more than ``limits.MAX_MODULES`` groups, the smallest joins its best neighbour."""
        while len(self.groups) > limits.MAX_MODULES:   # bounded: each turn removes one group
            self.index()
            gid = min(self.groups, key=lambda g: (self.sizes[g], self.groups[g][0]))
            into = self.neighbour(gid, None)
            if into is None:
                into = min((g for g in self.groups if g != gid), key=lambda g: (self.sizes[g], self.groups[g][0]))
            self.join(gid, into)


def _merge(groups: dict[int, list[str]], lines: Mapping[str, int], adjacency: Mapping[str, Mapping[str, float]],
           target: int) -> dict[int, list[str]]:
    merger = _Merger(groups, lines, adjacency)
    for _pass in range(len(groups) + 1):   # each pass removes a group, or stops
        if not merger.merge_small(target):
            break
    return merger.groups


def _split(members: list[str], lines: Mapping[str, int], target: int) -> list[list[str]]:
    pieces: list[list[str]] = [[]]
    count = 0
    for path in sorted(members):
        if pieces[-1] and count + lines[path] > target:
            pieces.append([])
            count = 0
        pieces[-1].append(path)
        count += lines[path]
    return pieces


def prefixes(files: Sequence[str], cap: int = limits.MAX_MODULE_PATHS) -> tuple[str, ...]:
    """Directory prefixes covering ``files`` (a sparse checkout's paths), at most ``cap``: deeper ones are folded
    into their parents until they fit. A file at the root is its own path."""
    dirs = {path.rsplit('/', 1)[0] if '/' in path else path for path in files}
    for _level in range(64):   # a path has at most this many levels that matter here
        kept = sorted(d for d in dirs if not any(d.startswith(f'{other}/') for other in dirs if other != d))
        if len(kept) <= cap:
            return tuple(kept)
        deepest = max(d.count('/') for d in kept)
        if deepest == 0:   # more top-level folders and root files than the cap: the whole checkout covers them
            return ('',)
        dirs = {d.rsplit('/', 1)[0] if d.count('/') == deepest else d for d in kept}
    return ('',)


def cluster(lines: Mapping[str, int], edges: Mapping[tuple[str, str], float]) -> list[Module]:
    """The modules of the source files ``lines`` (path -> line count) over ``edges``."""
    order = sorted(lines)
    if not order:
        return []
    target = target_lines(sum(lines.values()))
    adjacency: dict[str, dict[str, float]] = {path: {} for path in order}
    for (a, b), weight in edges.items():
        if a in adjacency and b in adjacency and weight > 0:
            adjacency[a][b] = adjacency[a].get(b, 0.0) + weight
            adjacency[b][a] = adjacency[b].get(a, 0.0) + weight
    community = _local_moves(order, lines, adjacency, 2 * target)
    groups: dict[int, list[str]] = defaultdict(list)
    for path in order:
        groups[community[path]].append(path)
    groups = _merge(dict(groups), lines, adjacency, target)
    pieces: list[list[str]] = []
    for members in groups.values():
        total = sum(lines[p] for p in members)
        pieces += _split(members, lines, target) if total > 2 * target and len(members) > 1 else [sorted(members)]
    # The count cap last, after the splits, so no split can take the count past it (a module may then pass twice the
    # target: the count is the harder bound, a mapper's shard takes at most four modules).
    capped = _Merger(dict(enumerate(pieces)), lines, adjacency)
    capped.cap_count()
    pieces = sorted(capped.groups.values(), key=lambda members: members[0])
    return [Module(f'm{index:04d}', tuple(members), sum(lines[p] for p in members), prefixes(members))
            for index, members in enumerate(pieces, 1)]
