"""The indexer's rows, exactly, on fixture repositories (repos/*.json): one test per language family."""
import pytest

from engineering.codekb.test import repo

#: The rows a test compares: names and paths, never ids, so a row reads the way an agent reads it. A file's own
#: module symbol (its top level, the caller of top-level calls) is left out of the symbol list.
SQL = {
    'symbols': 'SELECT f.path, s.kind, s.qualname, s.start_line, s.end_line, s.exported FROM symbols s '
               "JOIN files f ON f.id = s.file_id WHERE s.kind != 'module' OR s.qualname != f.path ORDER BY s.id",
    'imports': 'SELECT f.path, i.line, i.target, r.path FROM imports i JOIN files f ON f.id = i.file_id '
               'LEFT JOIN files r ON r.id = i.resolved_file_id ORDER BY i.id',
    'calls': 'SELECT cs.qualname, c.line, c.callee_name, ce.qualname, c.resolution FROM calls c '
             'JOIN symbols cs ON cs.id = c.caller_id LEFT JOIN symbols ce ON ce.id = c.callee_id ORDER BY c.id',
    'tests': 'SELECT tf.path, ts.qualname, gf.path, gs.qualname, t.reason FROM tests t '
             'JOIN files tf ON tf.id = t.test_file_id LEFT JOIN symbols ts ON ts.id = t.test_symbol_id '
             'LEFT JOIN files gf ON gf.id = t.target_file_id LEFT JOIN symbols gs ON gs.id = t.target_symbol_id '
             'ORDER BY 1, 5, 2, 4',
}


def _all_rows(tmp_path, name):
    out, _summary = repo.build_named(tmp_path, name)
    return {key: repo.rows(out, sql) for key, sql in SQL.items()}


def test_exact_rows(tmp_path):
    """Python (tier 1): definitions, methods by nesting, exports by the underscore rule, dotted and relative
    imports, calls resolved local, by import and by name, tests by import, call, name and path."""
    assert _all_rows(tmp_path, 'py_app') == {
        'symbols': [
            ('calc/cli.py', 'function', 'main', 5, 7, 1),
            ('calc/ops.py', 'constant', 'LIMIT', 4, 4, 1),
            ('calc/ops.py', 'function', 'add', 7, 9, 1),
            ('calc/ops.py', 'function', 'divide', 12, 13, 1),
            ('calc/ops.py', 'class', 'Calculator', 16, 23, 1),
            ('calc/ops.py', 'method', 'Calculator.total', 19, 20, 1),
            ('calc/ops.py', 'method', 'Calculator._reset', 22, 23, 0),
            ('calc/util.py', 'function', 'clamp', 1, 3, 1),
            ('tests/test_ops.py', 'function', 'test_add', 4, 5, 1),
            ('tests/test_ops.py', 'function', 'test_divide', 8, 9, 1),
        ],
        'imports': [
            ('calc/cli.py', 1, '.', 'calc/ops.py'),
            ('calc/cli.py', 2, '.ops', 'calc/ops.py'),
            ('calc/ops.py', 2, 'calc.util', 'calc/util.py'),
            ('tests/test_ops.py', 1, 'calc.ops', 'calc/ops.py'),
        ],
        'calls': [
            ('main', 6, 'divide', 'divide', 'import'),
            ('main', 7, 'Calculator', 'Calculator', 'import'),
            ('main', 7, 'total', 'Calculator.total', 'import'),
            ('add', 9, 'clamp', 'clamp', 'import'),
            ('Calculator.total', 20, 'add', 'add', 'local'),
            ('clamp', 3, 'max', None, 'unresolved'),
            ('clamp', 3, 'min', None, 'unresolved'),
            ('test_add', 5, 'add', 'add', 'import'),
            ('test_divide', 9, 'divide', 'divide', 'import'),
        ],
        'tests': [
            ('tests/test_ops.py', 'test_add', 'calc/ops.py', 'add', 'call'),
            ('tests/test_ops.py', 'test_divide', 'calc/ops.py', 'divide', 'call'),
            ('tests/test_ops.py', None, 'calc/ops.py', None, 'import'),
            ('tests/test_ops.py', 'test_add', 'calc/ops.py', 'add', 'name'),
            ('tests/test_ops.py', 'test_divide', 'calc/ops.py', 'divide', 'name'),
            ('tests/test_ops.py', None, 'calc/ops.py', None, 'path'),
        ],
    }


def test_exact_rows_typescript_and_tsx(tmp_path):
    """TypeScript and TSX (tier 1): exports by `export`, interfaces, arrow functions, tsconfig paths and relative
    imports, a call ambiguous between two methods of one name."""
    assert _all_rows(tmp_path, 'ts_app') == {
        'symbols': [
            ('src/app.tsx', 'function', 'App', 4, 7, 1),
            ('src/lib/math.ts', 'function', 'add', 2, 4, 1),
            ('src/lib/math.ts', 'function', 'hidden', 6, 6, 0),
            ('src/lib/math.ts', 'interface', 'Shape', 8, 10, 1),
            ('src/lib/math.ts', 'method', 'Shape.area', 9, 9, 1),
            ('src/lib/math.ts', 'class', 'Square', 12, 17, 1),
            ('src/lib/math.ts', 'method', 'Square.constructor', 13, 13, 1),
            ('src/lib/math.ts', 'method', 'Square.area', 14, 16, 1),
            ('src/lib/math.ts', 'function', 'square', 19, 19, 1),
        ],
        'imports': [
            ('src/app.tsx', 1, '@lib/math', 'src/lib/math.ts'),
            ('src/app.tsx', 2, './lib/math', 'src/lib/math.ts'),
            ('src/lib/math.test.ts', 1, './math', 'src/lib/math.ts'),
        ],
        'calls': [
            ('App', 5, 'Square', 'Square', 'import'),
            ('App', 6, 'add', 'add', 'import'),
            ('App', 6, 'area', None, 'ambiguous'),
            ('src/lib/math.test.ts', 3, 'test', None, 'unresolved'),
            ('src/lib/math.test.ts', 4, 'expect', None, 'unresolved'),
            ('src/lib/math.test.ts', 4, 'toBe', None, 'unresolved'),
            ('src/lib/math.test.ts', 4, 'add', 'add', 'import'),
            ('Square.area', 15, 'square', 'square', 'local'),
        ],
        'tests': [
            ('src/lib/math.test.ts', None, 'src/lib/math.ts', 'add', 'call'),
            ('src/lib/math.test.ts', None, 'src/lib/math.ts', None, 'import'),
            ('src/lib/math.test.ts', None, 'src/lib/math.ts', None, 'path'),
        ],
    }


def test_exact_rows_java_and_kotlin(tmp_path):
    """Java and Kotlin (tier 1): `public` and `private`, a Kotlin interface told by its keyword, class imports
    across the two languages."""
    assert _all_rows(tmp_path, 'jvm_app') == {
        'symbols': [
            ('src/main/java/com/example/calc/Calculator.java', 'class', 'Calculator', 6, 12, 1),
            ('src/main/java/com/example/calc/Calculator.java', 'method', 'Calculator.add', 7, 9, 1),
            ('src/main/java/com/example/calc/Calculator.java', 'method', 'Calculator.reset', 11, 11, 0),
            ('src/main/java/com/example/util/Helper.java', 'class', 'Helper', 3, 7, 1),
            ('src/main/java/com/example/util/Helper.java', 'method', 'Helper.clamp', 4, 6, 1),
            ('src/main/kotlin/com/example/shapes/Shapes.kt', 'interface', 'Shape', 5, 7, 1),
            ('src/main/kotlin/com/example/shapes/Shapes.kt', 'method', 'Shape.area', 6, 6, 1),
            ('src/main/kotlin/com/example/shapes/Shapes.kt', 'class', 'Square', 9, 11, 1),
            ('src/main/kotlin/com/example/shapes/Shapes.kt', 'method', 'Square.area', 10, 10, 1),
            ('src/main/kotlin/com/example/shapes/Shapes.kt', 'function', 'hidden', 13, 13, 0),
            ('src/test/java/com/example/calc/CalculatorTest.java', 'class', 'CalculatorTest', 3, 7, 1),
            ('src/test/java/com/example/calc/CalculatorTest.java', 'method', 'CalculatorTest.testAdd', 4, 6, 1),
        ],
        'imports': [
            ('src/main/java/com/example/calc/Calculator.java', 3, 'com.example.util.Helper',
             'src/main/java/com/example/util/Helper.java'),
            ('src/main/kotlin/com/example/shapes/Shapes.kt', 3, 'com.example.calc.Calculator',
             'src/main/java/com/example/calc/Calculator.java'),
        ],
        'calls': [
            ('Calculator.add', 8, 'clamp', 'Helper.clamp', 'import'),
            ('Helper.clamp', 5, 'max', None, 'unresolved'),
            ('Square.area', 10, 'Calculator', 'Calculator', 'import'),
            ('Square.area', 10, 'add', 'Calculator.add', 'import'),
            ('CalculatorTest.testAdd', 5, 'Calculator', 'Calculator', 'unique'),
            ('CalculatorTest.testAdd', 5, 'add', 'Calculator.add', 'unique'),
        ],
        'tests': [
            ('src/test/java/com/example/calc/CalculatorTest.java', 'CalculatorTest.testAdd',
             'src/main/java/com/example/calc/Calculator.java', 'Calculator', 'call'),
            ('src/test/java/com/example/calc/CalculatorTest.java', 'CalculatorTest.testAdd',
             'src/main/java/com/example/calc/Calculator.java', 'Calculator.add', 'call'),
            ('src/test/java/com/example/calc/CalculatorTest.java', 'CalculatorTest.testAdd',
             'src/main/java/com/example/calc/Calculator.java', 'Calculator.add', 'name'),
            ('src/test/java/com/example/calc/CalculatorTest.java', None,
             'src/main/java/com/example/calc/Calculator.java', None, 'path'),
        ],
    }


def test_exact_rows_go(tmp_path):
    """Go (tier 1): exports by the capital letter, a method named by its receiver, imports under go.mod's module."""
    assert _all_rows(tmp_path, 'go_app') == {
        'symbols': [
            ('ops/ops.go', 'function', 'Add', 6, 8, 1),
            ('ops/ops.go', 'function', 'divide', 10, 12, 0),
            ('ops/ops.go', 'struct', 'Calculator', 14, 16, 1),
            ('ops/ops.go', 'method', 'Calculator.Total', 18, 20, 1),
            ('ops/ops.go', 'interface', 'Shape', 22, 24, 1),
            ('ops/ops_test.go', 'function', 'TestAdd', 5, 9, 1),
            ('util/util.go', 'function', 'Clamp', 5, 8, 1),
        ],
        'imports': [
            ('ops/ops.go', 3, 'example.com/calc/util', 'util/util.go'),
            ('ops/ops_test.go', 3, 'testing', None),
            ('util/util.go', 3, 'fmt', None),
        ],
        'calls': [
            ('Add', 7, 'Clamp', 'Clamp', 'import'),
            ('Calculator.Total', 19, 'Add', 'Add', 'local'),
            ('TestAdd', 6, 'Add', 'Add', 'unique'),
            ('TestAdd', 7, 'Fail', None, 'unresolved'),
            ('Clamp', 6, 'Println', None, 'unresolved'),
        ],
        'tests': [
            ('ops/ops_test.go', 'TestAdd', 'ops/ops.go', 'Add', 'call'),
            ('ops/ops_test.go', 'TestAdd', 'ops/ops.go', 'Add', 'name'),
            ('ops/ops_test.go', None, 'ops/ops.go', None, 'path'),
        ],
    }


def test_exact_rows_rust(tmp_path):
    """Rust (tier 1): `pub`, an impl's functions as the type's methods, a trait's items as visible as the trait,
    `mod x;` and `use crate::` to their files."""
    assert _all_rows(tmp_path, 'rust_app') == {
        'symbols': [
            ('src/lib.rs', 'module', 'ops', 2, 2, 1),
            ('src/lib.rs', 'module', 'util', 3, 3, 0),
            ('src/ops.rs', 'function', 'add', 4, 6, 1),
            ('src/ops.rs', 'function', 'hidden', 8, 8, 0),
            ('src/ops.rs', 'struct', 'Calculator', 10, 12, 1),
            ('src/ops.rs', 'method', 'Calculator.total', 15, 17, 1),
            ('src/ops.rs', 'trait', 'Shape', 20, 22, 1),
            ('src/ops.rs', 'method', 'Shape.area', 21, 21, 1),
            ('src/ops.rs', 'module', 'tests', 25, 32, 0),
            ('src/ops.rs', 'function', 'tests.test_add', 29, 31, 0),
            ('src/util.rs', 'function', 'clamp', 1, 3, 1),
        ],
        'imports': [
            ('src/lib.rs', 2, 'mod ops', 'src/ops.rs'),
            ('src/lib.rs', 3, 'mod util', 'src/util.rs'),
            ('src/lib.rs', 5, 'crate::ops::add', 'src/ops.rs'),
            ('src/ops.rs', 1, 'crate::util::clamp', 'src/util.rs'),
            ('src/ops.rs', 26, 'super::*', None),
        ],
        'calls': [
            ('add', 5, 'clamp', 'clamp', 'import'),
            ('Calculator.total', 16, 'add', 'add', 'local'),
            ('tests.test_add', 30, 'assert_eq', None, 'unresolved'),
            ('clamp', 2, 'max', None, 'unresolved'),
        ],
        'tests': [],
    }


def test_exact_rows_tier_2_on_the_monorepo(tmp_path):
    """Tier 2 (C, C++, C#, PHP, Ruby, Scala, Bash, Swift): definitions with their nesting and visibility, calls by
    name, imports kept as written and never resolved."""
    assert _all_rows(tmp_path, 'monorepo') == {
        'symbols': [
            ('dotnet/Calc.cs', 'module', 'Example.Calc', 3, 10, 1),
            ('dotnet/Calc.cs', 'class', 'Example.Calc.Calculator', 5, 9, 1),
            ('dotnet/Calc.cs', 'method', 'Example.Calc.Calculator.Add', 7, 7, 1),
            ('dotnet/Calc.cs', 'method', 'Example.Calc.Calculator.Hidden', 8, 8, 0),
            ('native/calc.c', 'function', 'add', 5, 5, 1),
            ('native/calc.c', 'function', 'hidden', 7, 7, 0),
            ('native/calc.c', 'struct', 'point', 9, 9, 1),
            ('native/engine.cpp', 'module', 'engine', 3, 9, 1),
            ('native/engine.cpp', 'class', 'engine.Runner', 4, 7, 1),
            ('native/engine.cpp', 'method', 'engine.Runner.run', 6, 6, 1),
            ('native/engine.cpp', 'function', 'engine.step', 8, 8, 1),
            ('php/Calc.php', 'module', 'App\\Calc', 2, 2, 1),
            ('php/Calc.php', 'class', 'Calculator', 6, 9, 1),
            ('php/Calc.php', 'method', 'Calculator.add', 7, 7, 1),
            ('php/Calc.php', 'method', 'Calculator.hidden', 8, 8, 0),
            ('ruby/calc.rb', 'module', 'Calc', 3, 10, 1),
            ('ruby/calc.rb', 'class', 'Calc.Calculator', 5, 9, 1),
            ('ruby/calc.rb', 'method', 'Calc.Calculator.add', 6, 8, 1),
            ('scala/Calc.scala', 'class', 'Calculator', 5, 7, 1),
            ('scala/Calc.scala', 'method', 'Calculator.add', 6, 6, 1),
            ('scala/Calc.scala', 'trait', 'Shape', 9, 9, 1),
            ('scala/Calc.scala', 'method', 'Shape.area', 9, 9, 1),
            ('scripts/build.sh', 'function', 'build', 5, 7, 1),
            ('swift/Calc.swift', 'class', 'Calculator', 3, 7, 1),
            ('swift/Calc.swift', 'method', 'Calculator.add', 4, 6, 1),
            ('swift/Calc.swift', 'struct', 'Point', 9, 9, 1),
        ],
        'imports': [
            ('dotnet/Calc.cs', 1, 'System', None),
            ('native/calc.c', 1, 'calc.h', None),
            ('native/calc.c', 2, 'stdio.h', None),
            ('native/engine.cpp', 1, 'engine.h', None),
            ('php/Calc.php', 4, 'App\\Util\\Helper', None),
            ('ruby/calc.rb', 1, 'helper', None),
            ('scala/Calc.scala', 3, 'import example.util.Helper', None),
            ('scripts/build.sh', 2, './scripts/common.sh', None),
            ('swift/Calc.swift', 1, 'Foundation', None),
        ],
        'calls': [
            ('Example.Calc.Calculator.Add', 7, 'Max', None, 'unresolved'),
            ('add', 5, 'clamp', None, 'unresolved'),
            ('hidden', 7, 'printf', None, 'unresolved'),
            ('engine.Runner.run', 6, 'step', 'engine.step', 'local'),
            ('Calculator.add', 7, 'clamp', None, 'unresolved'),
            ('ruby/calc.rb', 1, 'require_relative', None, 'unresolved'),
            ('Calc.Calculator.add', 7, 'clamp', None, 'unresolved'),
            ('Calculator.add', 6, 'clamp', None, 'unresolved'),
            ('build', 6, 'make', None, 'unresolved'),
            ('Calculator.add', 5, 'clamp', None, 'unresolved'),
        ],
        'tests': [],
    }


@pytest.mark.parametrize('name', ['py_app', 'ts_app', 'jvm_app', 'go_app', 'rust_app', 'monorepo'])
def test_every_fixture_parses_whole(tmp_path, name):
    out, summary = repo.build_named(tmp_path, name)
    assert summary['status'] == 'built'
    assert repo.rows(out, "SELECT path, parse_status FROM files WHERE parse_status IN ('partial', 'error', "
                          "'timeout')") == []
