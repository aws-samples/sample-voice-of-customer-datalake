# Engineering agent image: Rust toolchain, and Node.js for a repository's TypeScript half
# (docs/autonomous-engineering.md → Runtime), pinned to the gate packs' [image] versions
# (templates/orchestration/gates/rust: Rust 1.99.1; typescript: Node 26; test_engineering_images.py holds them).
# Build from voc-datalake/ (docs/deployment.md, "engineeringImages"):  docker buildx build --platform linux/arm64 \
#   -f templates/orchestration/images/rust/Dockerfile --build-arg MOUNTPOINT_VERSION=<x.y.z> \
#   --build-arg MOUNTPOINT_SHA256=<sha256 of that release's arm64 .deb> --build-arg BOTO3_VERSION=<x.y.z> .
# The toolchain's own directories stay root's: `code` never owns a directory on anyone's PATH. A repository's
# rust-toolchain.toml installs into the rustup home under /opt/voc/cache, which `code` owns and no PATH names.
# AgentCore Runtime (platform version V2) runs arm64 images: built for linux/arm64 (docs/deployment.md).
FROM --platform=linux/arm64 public.ecr.aws/docker/library/rust:1.99.1-slim-bookworm

ARG MOUNTPOINT_VERSION
ARG MOUNTPOINT_SHA256
ARG BOTO3_VERSION
# The harness's own Python (8.00.00): CPython 3.15.3, python-build-standalone's 20261215 build, its tarball checked
# against the release's SHA256SUMS, root-owned at /opt/voc/python and on no PATH
# (templates/orchestration/images/common/install-python.sh; test_engineering_images.py holds every image to one pin).
COPY templates/orchestration/images/common/install-python.sh /tmp/install-python.sh
RUN sh /tmp/install-python.sh 3.15.3 20261215 f3cc37a6c2bc9e6e7b1dbae6c4b831a9c40721e06030b8421d0dc1669057e46d \
 && rm /tmp/install-python.sh
COPY templates/orchestration/images/common/install-base.sh templates/orchestration/images/common/harness-requirements.txt /tmp/base/
RUN sh /tmp/base/install-base.sh "$MOUNTPOINT_VERSION" "$MOUNTPOINT_SHA256" "$BOTO3_VERSION" /tmp/base/harness-requirements.txt \
 && rm -rf /tmp/base \
 && apt-get update && apt-get install -y --no-install-recommends pkg-config libssl-dev && rm -rf /var/lib/apt/lists/* \
 && rustup component add clippy rustfmt \
 && cp -a "$RUSTUP_HOME" /opt/voc/cache/rustup && mkdir -p /opt/voc/cache/cargo \
 && chown -R code:work /opt/voc/cache/rustup /opt/voc/cache/cargo
# Node.js from its official release tarball, checked against the release's SHASUMS256.txt, root-owned under /opt/node
# (on PATH through /usr/local/bin, which `code` cannot write): a repository's TypeScript half (rust-ts).
COPY templates/orchestration/images/common/install-node.sh /tmp/install-node.sh
RUN sh /tmp/install-node.sh 26.13.1 80a330b35415382878df18d41afbd106ea89bfb3be0087d6608e289a14c5cc7d \
 && rm /tmp/install-node.sh

# Kiro CLI (7.53.00, the Kiro harness: -c engineeringHarness), pinned, its archive checked against the sha256 Kiro
# publishes in its release index (templates/orchestration/images/common/install-kiro.sh; test_engineering_images.py
# holds the version equal to harness/kiro.py KIRO_CLI_VERSION).
COPY templates/orchestration/images/common/install-kiro.sh /tmp/install-kiro.sh
RUN sh /tmp/install-kiro.sh 3.12.0 8a2cb33eedd3f151a35b3c5a615da7d6419fbab161193f5ae2a983a9f356400e \
 && rm /tmp/install-kiro.sh

# The code knowledge base's indexer (KB-2): tree-sitter and 15 grammar wheels for 16 languages (common/kb/requirements.txt: wheels only,
# each pinned with its sha256) root-owned in /opt/voc/kb/site for the harness's own Python, their licences in
# /opt/voc/kb/licenses; the codekb package without its tests and eval, the package detector it reads
# (knowledge/workspaces.py, with the globs it matches by, knowledge/globs.py), the packages' dependency graph (knowledge/package_graph.py), the shards' budget the
# harness holds a mapper to (knowledge/shards.py) and /opt/voc/kb.py (check, index). test_engineering_kb_images.py holds the pins to
# codekb/languages.py and the copies to the package.
COPY templates/orchestration/images/common/kb/requirements.txt templates/orchestration/images/common/kb/install-kb.sh /tmp/kb/
RUN sh /tmp/kb/install-kb.sh /tmp/kb/requirements.txt && rm -rf /tmp/kb

COPY lambda/engineering/runtime/unit_runner.py /opt/voc/unit_runner.py
# The harness, root-owned and outside the checkout: the runtime's pure modules and the harness package.
COPY lambda/engineering/__init__.py /opt/voc/engineering/__init__.py
COPY lambda/engineering/runtime/__init__.py lambda/engineering/runtime/interface.py lambda/engineering/runtime/tokens.py lambda/engineering/runtime/checkout.py lambda/engineering/runtime/checkpoints.py lambda/engineering/runtime/outputs.py lambda/engineering/runtime/listing.py lambda/engineering/runtime/unit_runner.py /opt/voc/engineering/runtime/
COPY lambda/engineering/connectors/__init__.py lambda/engineering/connectors/identity.py lambda/engineering/connectors/deps_layout.py /opt/voc/engineering/connectors/
# The engineering scope's one reader (identity.py's WORKSPACE, -c engineeringWorkspace) and the workspace id check.
COPY lambda/shared/__init__.py lambda/shared/engineering_scope.py lambda/shared/workspace_ids.py lambda/shared/plugin_identity.py lambda/shared/plugin_capabilities.py lambda/shared/plugin_capabilities.json /opt/voc/shared/
COPY lambda/engineering/runtime/harness/*.py /opt/voc/engineering/runtime/harness/
# The deterministic gate (7.50.00, the gate runner's run_gate): the stdlib-only gate modules, the orchestration loader
# (bundle.py, never the compiler) and its bundle, and the gate packs at /opt/voc/gates
# (quality_gate/packs.py default_packs_dir in an image).
COPY lambda/engineering/quality_gate/__init__.py lambda/engineering/quality_gate/packs.py lambda/engineering/quality_gate/checks.py lambda/engineering/quality_gate/runner.py lambda/engineering/quality_gate/text.py /opt/voc/engineering/quality_gate/
COPY lambda/engineering/orchestration/__init__.py lambda/engineering/orchestration/bundle.py /opt/voc/engineering/orchestration/
COPY templates/orchestration/bundle.json /opt/voc/orchestration/bundle.json
# The compiled Kiro agent configs (7.53.00): the Kiro harness writes a session's agent from its role's.
COPY templates/orchestration/kiro-agents/ /opt/voc/orchestration/kiro-agents/
COPY templates/orchestration/gates/ /opt/voc/gates/
COPY templates/orchestration/images/common/harness.py /opt/voc/harness.py
COPY lambda/engineering/codekb/*.py /opt/voc/engineering/codekb/
COPY lambda/engineering/codekb/index/*.py /opt/voc/engineering/codekb/index/
COPY lambda/engineering/codekb/queries/ /opt/voc/engineering/codekb/queries/
COPY lambda/engineering/knowledge/__init__.py lambda/engineering/knowledge/workspaces.py lambda/engineering/knowledge/globs.py lambda/engineering/knowledge/package_graph.py lambda/engineering/knowledge/shards.py /opt/voc/engineering/knowledge/
COPY templates/orchestration/images/common/kb/kb.py /opt/voc/kb.py
# The benchmark's runner (8.00.00, G249): a coach's proposed skill version measured on the eval cases in a session of
# its own, each case's check run as `code` through the runner (runtime/harness/benchmark_cmd.py): the standard-library
# benchmark modules and the shipped eval cases (templates/orchestration/evals) at /opt/voc/evals.
COPY lambda/engineering/benchmark/__init__.py lambda/engineering/benchmark/limits.py lambda/engineering/benchmark/cases.py lambda/engineering/benchmark/runner.py lambda/engineering/benchmark/process.py lambda/engineering/benchmark/candidate.py lambda/engineering/benchmark/exchange.py lambda/engineering/benchmark/case_budget.py /opt/voc/engineering/benchmark/
COPY templates/orchestration/evals/ /opt/voc/evals/
COPY templates/orchestration/images/common/entrypoint.sh templates/orchestration/images/common/walls.sh /opt/voc/
COPY templates/orchestration/images/common/check-runner.sh templates/orchestration/images/rust/ready.sh templates/orchestration/images/rust/validate.sh /opt/voc/hooks/

# The proxies (cargo, rustc) stay in the root-owned /usr/local/cargo/bin on PATH; the toolchains they run and the
# registry cache live in /opt/voc/cache (CARGO_HOME, RUSTUP_HOME), whose bin directories no PATH names.
ENV CARGO_INCREMENTAL=0 CARGO_HOME=/opt/voc/cache/cargo RUSTUP_HOME=/opt/voc/cache/rustup \
    NPM_CONFIG_CACHE=/opt/voc/cache/npm
WORKDIR /work
EXPOSE 8080
# The runner starts as root only to drop every command to `code` or `unit` (unit_runner.sandboxed_argv).
ENTRYPOINT ["sh", "/opt/voc/entrypoint.sh"]
