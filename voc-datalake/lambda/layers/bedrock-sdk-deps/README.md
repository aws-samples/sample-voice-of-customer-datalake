# bedrock-sdk-deps layer

boto3 and botocore, pinned together, for the Bedrock data retention resource
(`lambda/custom_resources/fable_retention/`, `lib/stacks/engineering-fable-retention.ts`; docs/deployment.md,
`engineeringFableRetention`). Deployed as `FableRetentionSdkLayer` in VocProcessingStack, attached ONLY to that
resource's handler, and only where the resource is made. It is absent without `-c engineeringAgents=true`, under
`-c inferenceScope=eu` (Fable is granted to nobody there) and with every role on Kiro (`-c engineeringHarness=kiro`).

Unlike every other layer, it keeps the AWS SDK: the Lambda Python runtime's botocore may predate
`GetAccountDataRetention` and `PutAccountDataRetention`, so the pair ships here as a matched pair and shadows the
runtime's (`lib/utils/python-layer-bundling.ts` `keepSdk`, `scripts/build-layers.sh` `SDK_LAYERS`; the OPT-OUT note in
python-layer-bundling.ts). The handler checks at its start that the loaded botocore knows both operations; a missing
one is recorded (`unknown`, Fable stays refused) with a notice that points here: ship a boto3 and botocore that know
it.

Only `requirements.txt` matters here. The deployed layer contains ONLY what pip installs from it, via
`lib/utils/python-layer-bundling.ts` at CDK synth time, or `scripts/build-layers.sh` for manual builds.

Do NOT place first-party code in this directory: it will silently not deploy.
