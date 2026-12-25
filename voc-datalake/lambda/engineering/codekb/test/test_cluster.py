"""Modules: clusters of the import and call graph, deterministic, within their size, at most MAX_MODULES."""
import random

from engineering.codekb import limits
from engineering.codekb.index import cluster


def _graph(seed: int, groups: int = 6, files: int = 40):
    """``groups`` dense families of ``files`` files (300 lines each), wired inside, barely across."""
    rng = random.Random(seed)
    lines = {f'g{g}/f{i:03d}.py': 300 for g in range(groups) for i in range(files)}
    imports: dict[str, list[str]] = {}
    for g in range(groups):
        members = [f'g{g}/f{i:03d}.py' for i in range(files)]
        for path in members:
            imports[path] = rng.sample(members, 4)
    imports['g0/f000.py'].append('g1/f000.py')
    return lines, imports


def test_clusters_are_deterministic():
    lines, imports = _graph(7)
    edges = cluster.edges_for(sorted(lines), imports, {})
    assert cluster.cluster(lines, edges) == cluster.cluster(dict(reversed(list(lines.items()))), edges)


def test_dense_families_become_their_own_modules_within_twice_the_target():
    lines, imports = _graph(3)
    modules = cluster.cluster(lines, cluster.edges_for(sorted(lines), imports, {}))
    target = cluster.target_lines(sum(lines.values()))
    assert all(module.lines <= 2 * target for module in modules)
    for module in modules:   # no module mixes two families
        assert len({path.split('/')[0] for path in module.files}) == 1
    assert sorted(path for module in modules for path in module.files) == sorted(lines)


def test_modules_are_numbered_in_the_order_of_their_first_path():
    lines, imports = _graph(5)
    modules = cluster.cluster(lines, cluster.edges_for(sorted(lines), imports, {}))
    assert [m.key for m in modules] == [f'm{i:04d}' for i in range(1, len(modules) + 1)]
    assert [m.files[0] for m in modules] == sorted(m.files[0] for m in modules)


def test_isolated_small_files_join_a_neighbour_rather_than_stay_alone():
    lines = {'a/x.py': 10, 'b/y.py': 10, 'c/z.py': 10}
    modules = cluster.cluster(lines, {})
    assert [m.files for m in modules] == [('a/x.py', 'b/y.py', 'c/z.py')]


def test_a_cluster_over_twice_the_target_is_split_in_path_order():
    lines = {f'big/f{i:03d}.py': 1_000 for i in range(30)}
    edges = {(f'big/f{i:03d}.py', f'big/f{j:03d}.py'): 3.0 for i in range(30) for j in range(i + 1, 30)}
    modules = cluster.cluster(lines, edges)
    assert all(m.lines <= 2 * limits.MODULE_TARGET_LINES for m in modules)
    assert len(modules) >= 3


def test_there_are_never_more_than_max_modules(monkeypatch):
    monkeypatch.setattr(limits, 'MAX_MODULES', 5)
    lines = {f'd{i}/f.py': limits.MODULE_TARGET_LINES for i in range(20)}
    assert len(cluster.cluster(lines, {})) <= 5


def test_a_modules_paths_are_folded_up_to_the_cap():
    files = [f'src/a{i}/b/c.py' for i in range(30)]
    assert cluster.prefixes(files, cap=20) == ('src',)
    assert cluster.prefixes(['a/b/c.py', 'a/b/d.py', 'top.py']) == ('a/b', 'top.py')
