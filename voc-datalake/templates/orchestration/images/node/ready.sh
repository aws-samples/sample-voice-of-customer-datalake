#!/bin/sh
# Ready hook: warm the shared npm cache with the TypeScript gate tools so an agent starts warm.
# Reaches only the Node egress allowlist's registry (registry.npmjs.org).
set -eu
# Hooks run as root before any repository code: never from a directory a repository can write.
cd /
npm cache add typescript@6.0.3 eslint@10.17.0 vitest@5.1.2 >/dev/null   # (voc-datalake/package.json's own pins)
node -e 'if (Number(process.versions.node.split(".")[0]) < 22) process.exit(1)'
chown -R code:work /opt/voc/cache
