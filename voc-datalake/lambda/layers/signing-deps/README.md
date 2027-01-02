# signing-deps layer

cryptography (+ cffi, pycparser) and pypdf, built once per stack that uses it (`lib/utils/dependency-layers.ts`
`SIGNING_LAYER_DIR`):

- **VocApiStack, `SigningDepsLayer`.** cryptography is the RSA-SHA1 primitive of CloudFront signed URLs
  (`shared/cloudfront_signing.py`: persona avatars, prototypes) and verifies the RS256 MCP OAuth access tokens
  (`shared/mcp_oauth_jwt.py`). pypdf is the Documents Library's PDF text reader (`shared/library_extract.py`); it is
  here because this is the projects API's own layer and VocApiStack has no room for another layer. Attached ONLY to
  `SIGNING_LAYER_FUNCTION_IDS` (`ProjectsApi`, `ProjectsAssistWorker`) and the global MCP function
  (`lib/stacks/api-mcp-oauth.ts`).
- **VocProcessingStack, `EngineeringBroker/SigningDepsLayer`.** cryptography signs the GitHub App's RS256 JWT
  (`engineering/connectors/github.py`). Attached to the engineering broker and the GitHub Apps' token function
  (`lib/stacks/engineering-broker.ts`, `lib/stacks/engineering-app-tokens.ts`); absent with
  `-c engineeringAgents=false`. This copy carries pypdf unused (`scripts/audit/allowlists/py_layers.json`).

Only `requirements.txt` matters here. The deployed layer contains ONLY what
pip installs from it, via `lib/utils/python-layer-bundling.ts` at CDK synth
time, or `scripts/build-layers.sh` for manual builds (same recipe, guarded by
`lib/utils/python-layer-bundling.test.ts`).

Do NOT place first-party code in this directory: it will silently not deploy.

Notes:

- `python/` is local build output from `scripts/build-layers.sh`; it is
  excluded from the CDK asset and can be deleted at any time.
- The bundling strips what the Lambda runtime already ships (boto3, botocore,
  s3transfer, jmespath, python-dateutil, six, urllib3: a layer copy would
  shadow the runtime's, issue #194) and what never runs in Lambda (`bin/`,
  `*.pyi`, `*-stubs`, packaged `tests/`): `LAYER_STRIP` in
  `lib/utils/python-layer-bundling.ts`. If you ever need a newer SDK than the
  runtime ships, vendor boto3 AND botocore together and remove that strip
  (`keepSdk`, as `../bedrock-sdk-deps` does).
- `scripts/audit/py_layers.py` (a gate step) reports a library no attached
  function reaches, one only a few of them reach, a layer a function reaches
  nothing of, and a function that imports a library none of its layers ships
  (docs/code-audit.md).
