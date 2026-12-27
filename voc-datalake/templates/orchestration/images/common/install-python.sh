#!/bin/sh
# The harness's own Python (8.00.00): one pinned CPython for the runner, the harness, the code knowledge base's indexer
# and the namespaces' forwarder, at /opt/voc/python, the same release in every image whatever its base ships (Debian
# bookworm's python3 is 3.11, Ubuntu noble's 3.12). Run as root at build time, first: install-base.sh installs boto3
# into it, install-kb.sh the indexer's wheels for it. A repository's own toolchain never uses it: no PATH names it
# (the python image's repositories build with the base image's own Python).
#
# Usage: install-python.sh <version> <release> <sha256 of that build's aarch64 linux-gnu install_only_stripped tarball>
# The build is python-build-standalone's (https://github.com/astral-sh/python-build-standalone, the CPython builds uv
# installs): relocatable, linked against glibc 2.17 and nothing newer, so it runs on every image's base. The version,
# its release and the tarball's sha256 are pinned in the Dockerfile, as the release's SHA256SUMS lists them, and
# checked here: the build fails rather than install an archive it cannot verify. Root's tree, which neither `unit`
# nor `code` can write.
set -eu
version="${1:?the CPython version to install}"
release="${2:?the python-build-standalone release (its date tag) that built it}"
expected="${3:?the sha256 of that build's aarch64 linux-gnu install_only_stripped tarball}"
case "$(dpkg --print-architecture)" in
  arm64) arch=aarch64 ;;
  *) echo 'the CPython build pinned here is for linux-arm64 (AgentCore Runtime V2 runs arm64)' >&2; exit 1 ;;
esac
apt-get update
apt-get install -y --no-install-recommends ca-certificates curl
curl -fsSLo /tmp/python.tar.gz \
  "https://github.com/astral-sh/python-build-standalone/releases/download/${release}/cpython-${version}+${release}-${arch}-unknown-linux-gnu-install_only_stripped.tar.gz"
echo "${expected}  /tmp/python.tar.gz" | sha256sum -c -
mkdir -p /opt/voc
tar -xzf /tmp/python.tar.gz -C /opt/voc --no-same-owner
rm -f /tmp/python.tar.gz
apt-get purge -y curl
apt-get autoremove -y
rm -rf /var/lib/apt/lists/*
chown -R root:root /opt/voc/python
chmod -R go-w /opt/voc/python
# The interpreter says the version it is; the build fails otherwise.
shown=$(/opt/voc/python/bin/python3 -I -c 'import platform; print(platform.python_version())')
[ "$shown" = "$version" ] || { echo "the harness's Python says '${shown}', not ${version}" >&2; exit 1; }
