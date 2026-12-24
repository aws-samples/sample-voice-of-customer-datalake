# engineering-ci-deps layer

PyYAML for `lambda/engineering/connectors/ci_yaml.py`, the engineering broker's strict reader of a GitLab project's
CI files (docs/autonomous-engineering.md, "CI definitions on GitLab"). Deployed as `EngineeringBroker/CiDepsLayer` in
VocProcessingStack (`lib/stacks/engineering-broker.ts`) and attached ONLY to the broker. It is absent with
`-c engineeringAgents=false`.

Only `requirements.txt` matters here. The deployed layer contains ONLY what pip installs from it, via
`lib/utils/python-layer-bundling.ts` at CDK synth time, or `scripts/build-layers.sh` for manual builds.

Do NOT place first-party code in this directory: it will silently not deploy.
