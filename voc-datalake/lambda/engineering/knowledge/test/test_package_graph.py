"""The packages' dependency graph (knowledge/package_graph.py): each ecosystem's declared siblings, never a registry's
package, and a change's impact walked through the dependents."""
from engineering.knowledge.package_graph import DECLARED, IMPORTS, MAX_IMPACTED, Edge, declared_edges, holder, impacted
from engineering.knowledge.workspaces import detect


def _edges(manifests: dict[str, str]) -> set[tuple[str, str]]:
    layout = detect(list(manifests), manifests)
    found = declared_edges(layout, manifests)
    assert all(edge.reason == DECLARED for edge in found)
    return {(edge.src, edge.dst) for edge in found}


def test_npm_siblings_by_name_in_every_dependency_table_and_never_a_registry_package():
    manifests = {
        'package.json': '{"name": "root", "workspaces": ["packages/*"]}',
        'packages/core/package.json': '{"name": "@acme/core", "dependencies": {"left-pad": "1.0.0"}}',
        'packages/web/package.json': '{"name": "@acme/web", "dependencies": {"@acme/core": "*"}, '
                                     '"devDependencies": {"@acme/testkit": "*"}}',
        'packages/testkit/package.json': '{"name": "@acme/testkit", "peerDependencies": {"@acme/core": "*"}}',
    }
    assert _edges(manifests) == {('packages/web', 'packages/core'), ('packages/web', 'packages/testkit'),
                                 ('packages/testkit', 'packages/core')}


def test_cargo_by_name_rename_and_path():
    manifests = {
        'Cargo.toml': '[workspace]\nmembers = ["crates/*"]\n',
        'crates/core/Cargo.toml': '[package]\nname = "core"\n',
        'crates/util/Cargo.toml': '[package]\nname = "util"\n',
        'crates/app/Cargo.toml': ('[package]\nname = "app"\n[dependencies]\nserde = "1"\n'
                                  'base = { package = "core", version = "0.1" }\n'
                                  '[dev-dependencies]\nhelpers = { path = "../util" }\n'),
    }
    assert _edges(manifests) == {('crates/app', 'crates/core'), ('crates/app', 'crates/util')}


def test_python_go_gradle_and_maven_siblings():
    python = {'lib/pyproject.toml': '[project]\nname = "acme_lib"\n',
              'svc/pyproject.toml': '[project]\nname = "svc"\ndependencies = ["Acme-Lib>=1", "requests"]\n'}
    assert _edges(python) == {('svc', 'lib')}
    go = {'core/go.mod': 'module example.org/acme/core\n',
          'api/go.mod': 'module example.org/acme/api\n\nrequire (\n\texample.org/acme/core v0.0.0\n)\n'}
    assert _edges(go) == {('api', 'core')}
    gradle = {'settings.gradle': "include ':core', ':app'\n", 'core/build.gradle': '',
              'app/build.gradle': "dependencies { implementation project(':core') }\n"}
    assert ('app', 'core') in _edges(gradle)
    maven = {'pom.xml': '<project><modules><module>core</module><module>web</module></modules></project>',
             'core/pom.xml': '<project/>',
             'web/pom.xml': '<project><dependencies><dependency><groupId>x</groupId><artifactId>core</artifactId>'
                            '</dependency></dependencies></project>'}
    assert ('web', 'core') in _edges(maven)


def test_a_manifest_that_does_not_read_is_no_edge():
    manifests = {'a/package.json': '{"name": "a", "dependencies": ', 'b/package.json': '{"name": "b"}'}
    assert _edges(manifests) == set()


def test_the_impact_walks_the_dependents_once_each_an_import_before_a_declared_edge():
    edges = [Edge('web', 'core', DECLARED), Edge('web', 'core', IMPORTS), Edge('cli', 'web', DECLARED),
             Edge('core', 'base', IMPORTS), Edge('docs', 'cli', IMPORTS)]
    reached = impacted(['core'], edges)
    assert [(r.package, r.via, r.reason, r.depth) for r in reached] == [
        ('core', None, None, 0), ('web', 'core', IMPORTS, 1), ('cli', 'web', DECLARED, 2), ('docs', 'cli', IMPORTS, 3)]
    assert 'base' not in {r.package for r in reached}   # what core depends on is not impacted by it


def test_the_impact_is_bounded_and_a_cycle_ends():
    chain = [Edge(f'p{n + 1}', f'p{n}', IMPORTS) for n in range(MAX_IMPACTED + 10)]
    assert len(impacted(['p0'], chain)) == MAX_IMPACTED
    assert {r.package for r in impacted(['a'], [Edge('a', 'b', IMPORTS), Edge('b', 'a', IMPORTS)])} == {'a', 'b'}


def test_a_path_is_held_by_the_deepest_package_above_it():
    packages = ['.', 'packages', 'packages/web']
    assert holder('packages/web/src/app.ts', packages) == 'packages/web'
    assert holder('packages/README.md', packages) == 'packages'
    assert holder('tools/x.py', packages) == '.'
