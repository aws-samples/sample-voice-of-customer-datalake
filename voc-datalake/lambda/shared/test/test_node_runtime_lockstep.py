"""Guard test for the Node.js major, mirrored in the workflows and the CDK (7.104.00 review, Q3).

The Node twin of `test_python_runtime_lockstep.py`. Every `.github/workflows/*.yml` that sets up Node names the pin,
`.nvmrc`'s exact version, in `actions/setup-node`'s `node-version` (`TestNodePin`); the CDK stacks under `lib/` declare `lambda.Runtime.NODEJS_*_X` for the
three Node Lambdas (`voc-chat-stream`, `voc-plan-step`, the CDN signing-key custom resource), which decides the Node
they execute on. Nothing tied the two together: 7.104.00 moved the Lambdas to Node 26 while CI stayed on 24, so the
stream package's tests and the bundles' build ran on a Node no Lambda runs.

One exception, by AWS's limit and named here so it is never read as drift: the voice relay
(`lib/stacks/voice-relay.ts`) is not a Lambda. It runs on Amazon Bedrock AgentCore Runtime's direct code deployment,
whose newest Node is `NODE_22`, and is bundled on `Runtime.NODEJS_22_X`'s image to match. Its file is left out of
the comparison, and `test_the_voice_relay_is_the_one_exception` holds it to `NODE_22` so that the exclusion is looked
at again when AgentCore takes a newer Node.

Since 7.291.00 one exact Node is pinned (the owner, 2026-12-04: "move all to 24 and pin it"): the root `.nvmrc` and
`.node-version` name it, every workflow sets it up, the Node Lambdas run its major, the agent images install it, and
every Node package's `engines` takes its major only (`TestNodePin`).

A full checkout is required, as for every lockstep test ("A full checkout is required" in `shared/test/repo_paths.py`).
"""
import json
import re

from shared.test.repo_paths import repo_root

_CDK_DIR = repo_root() / 'lib'
_WORKFLOWS_DIR = repo_root().parent / '.github' / 'workflows'
# AgentCore Runtime's direct code deployment takes NODE_22 at the newest: the relay is not a Lambda (docstring).
_AGENTCORE_RELAY = _CDK_DIR / 'stacks' / 'voice-relay.ts'
_AGENTCORE_NODE = '22'


def _lambda_node_majors() -> set[str]:
    """Every distinct major named by a `Runtime.NODEJS_<major>_X` in `lib/`'s stacks, tests and the relay left out."""
    found: set[str] = set()
    for source in _CDK_DIR.rglob('*.ts'):
        if source == _AGENTCORE_RELAY or source.name.endswith('.test.ts'):
            continue
        found.update(re.findall(r'Runtime\.NODEJS_(\d+)_X\b', source.read_text(encoding='utf-8')))
    return found


def _workflow_node_sources() -> dict[str, list[str]]:
    """Each workflow's setup-node inputs that name its Node (`node-version: <v>`, `node-version-file: <f>`), by file
    name; a workflow that sets up no Node is absent."""
    sources: dict[str, list[str]] = {}
    for workflow in sorted(_WORKFLOWS_DIR.glob('*.yml')):
        text = workflow.read_text(encoding='utf-8')
        named = [f'{key}: {value}' for key, value in
                 re.findall(r'^\s*(node-version(?:-file)?):\s*[\'"]?([^\'"\s#]+)', text, re.MULTILINE)]
        steps = len(re.findall(r'uses:\s*actions/setup-node@', text))
        assert len(named) == steps, f'{workflow.name}: {steps} setup-node steps, {len(named)} node-version(-file) lines'
        if named:
            sources[workflow.name] = named
    return sources


class TestNodeRuntimeMirror:
    """Both sides readable, the stacks agreeing among themselves, and CI on their major."""

    def test_the_lambda_runtime_is_findable(self):
        """The positive control for the CDK side: a refactor the regex cannot see would compare against nothing."""
        assert _lambda_node_majors(), 'parsed no Runtime.NODEJS_*_X from lib/ (the relay left out): parser drift?'

    def test_the_stacks_agree_among_themselves(self):
        majors = _lambda_node_majors()
        assert len(majors) == 1, f'lib/ declares more than one Lambda Node runtime: {sorted(majors)}'

    def test_the_workflows_that_set_up_node_are_findable(self):
        """The positive control for the CI side (each reads the pin, whose major the Lambdas run: TestNodePin)."""
        sources = _workflow_node_sources()
        assert len(sources) >= 5, f'found {len(sources)} workflows that set up Node under {_WORKFLOWS_DIR}: drift?'

    def test_the_voice_relay_is_the_one_exception(self):
        """The relay runs on AgentCore's NODE_22 and bundles on NODEJS_22_X's image; when AgentCore takes a newer
        Node, move it and drop the exclusion above."""
        source = _AGENTCORE_RELAY.read_text(encoding='utf-8')
        assert (re.findall(r"runtime:\s*'NODE_(\d+)'", source), re.findall(r'Runtime\.NODEJS_(\d+)_X\b', source)) == (
            [_AGENTCORE_NODE], [_AGENTCORE_NODE])


_REPO = repo_root().parent
_IMAGES = repo_root() / 'templates' / 'orchestration' / 'images'
#: The packages whose `engines.node` holds the pin's range: the root, the Kiro ACP bridge, and the four Node packages
#: of voc-datalake (the CDK app, the web app, its end-to-end suite, the assistant's stream Lambdas).
_ENGINES_PACKAGES = ('package.json', 'tools/kiro-acp-bridge/package.json', 'voc-datalake/package.json',
                     'voc-datalake/frontend/package.json', 'voc-datalake/frontend/e2e/package.json',
                     'voc-datalake/lambda/stream/package.json')
#: The local floor `engines` keeps (README: Node.js 26.13.0 or later runs everything); the pin's major caps it.
_ENGINES_FLOOR = '26.13.0'


def _pin() -> str:
    """The one Node version (the owner, 2026-12-04: "move all to 24 and pin it"; 26.13.1 since 7.407.00): the root `.nvmrc`."""
    return (_REPO / '.nvmrc').read_text(encoding='utf-8').strip()


class TestNodePin:
    """One exact Node everywhere voc-multiplayer names one, so none can drift: the root `.nvmrc` and `.node-version`,
    every workflow's setup-node, the Node Lambdas' major, the agent images' Node, and every package's `engines`."""

    def test_the_pin_is_one_exact_version_in_both_files(self):
        pin = _pin()
        assert (re.fullmatch(r'\d+\.\d+\.\d+', pin) is not None,
                (_REPO / '.node-version').read_text(encoding='utf-8').strip()) == (True, pin)

    def test_every_workflow_sets_up_the_pin(self):
        """Every setup-node step names the pin's exact version, literally: two workflows (ai-review, pr-description)
        check out only the default branch's trusted scripts, so a `node-version-file: .nvmrc` would not be there."""
        off = {name: named for name, named in _workflow_node_sources().items() if set(named) != {f'node-version: {_pin()}'}}
        assert not off, f'these workflows set up a Node other than the pin {_pin()}: {off}'

    def test_the_node_lambdas_run_the_pins_major(self):
        assert _lambda_node_majors() == {_pin().split('.')[0]}

    def test_the_agent_images_install_the_pin(self):
        """The python and rust images install it (install-node.sh <version>); the node image starts from it."""
        installed = {name: re.findall(r'install-node\.sh (\d+\.\d+\.\d+) ', (_IMAGES / name / 'Dockerfile').read_text())
                     for name in ('python', 'rust')}
        base = re.findall(r'library/node:(\d+\.\d+\.\d+)-', (_IMAGES / 'node' / 'Dockerfile').read_text())
        assert (installed, base) == ({'python': [_pin()], 'rust': [_pin()]}, [_pin()])

    def test_every_package_takes_the_pins_major_and_no_other(self):
        major = int(_pin().split('.')[0])
        want = f'>={_ENGINES_FLOOR} <{major + 1}'
        found = {path: json.loads((_REPO / path).read_text(encoding='utf-8')).get('engines', {}).get('node')
                 for path in _ENGINES_PACKAGES}
        assert (found, _ENGINES_FLOOR.split('.', maxsplit=1)[0]) == (dict.fromkeys(_ENGINES_PACKAGES, want),
                                                                     str(major))

