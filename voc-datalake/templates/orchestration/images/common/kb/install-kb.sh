#!/bin/sh
# The code knowledge base's indexer in an engineering image (run as root at build time, after install-base.sh):
# the tree-sitter binding and the grammar wheels of requirements.txt, for the harness's own Python (/opt/voc/python,
# install-python.sh), into /opt/voc/kb/site (root-owned, read-only: neither `unit` nor `code` can change what parses
# their code), and each wheel's licence into /opt/voc/kb/licenses/<distribution>/.
#
# Usage: install-kb.sh <requirements.txt>
# Wheels only, every one checked against its pinned sha256, no dependency resolved (each pin is listed): the build
# fails rather than install anything it cannot verify.
set -eu
requirements="${1:?the pinned requirements file (templates/orchestration/images/common/kb/requirements.txt)}"
site=/opt/voc/kb/site
licenses=/opt/voc/kb/licenses
/opt/voc/python/bin/python3 -I -m pip install --no-cache-dir --require-hashes --only-binary=:all: \
  --no-deps --no-compile --target "$site" -r "$requirements"
mkdir -p "$licenses"
for info in "$site"/*.dist-info; do
  name="$(basename "$info" .dist-info)"
  mkdir -p "$licenses/$name"
  find "$info" -maxdepth 2 -type f \( -iname 'LICENSE*' -o -iname 'COPYING*' -o -iname 'NOTICE*' \) \
    -exec cp {} "$licenses/$name/" \;
done
chown -R root:root /opt/voc/kb
chmod -R a-w,a+rX /opt/voc/kb
