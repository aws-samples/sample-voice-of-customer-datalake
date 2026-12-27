#!/bin/sh
# Validate hook: the toolchain runs and the unit runner answers.
set -eu
# Hooks run as root before any repository code: never from a directory a repository can write.
cd /
cargo --version
cargo clippy --version
cargo fmt --version
node --version
git --version
# The code knowledge base: every grammar loads and parses with this binding, and SQLite has FTS5 (the
# harness's own Python, /opt/voc/python, which the binding was installed for).
/opt/voc/python/bin/python3 -I /opt/voc/kb.py check
exec sh /opt/voc/hooks/check-runner.sh cargo --version
