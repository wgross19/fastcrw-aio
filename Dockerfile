# syntax=docker/dockerfile:1@sha256:2780b5c3bab67f1f76c781860de469442999ed1a0d7992a5efdf2cffc0e3d769
# checkov:skip=CKV_DOCKER_3: s6-overlay requires root init so cont-init scripts can prepare state before services drop privileges
# checkov:skip=CKV_DOCKER_8: s6-overlay entrypoint must start as root so init scripts can prepare filesystem state before dropping privileges

# =============================================================================
# fastcrw-aio
#
# Builds the pinned crw-server from fastcrw/crw with a Rust
# cargo-chef multi-stage build, then overlays the shared aio-base s6 runtime,
# bundles the LightPanda JS renderer, curl (with its shared-lib closure) and a
# healthcheck. Exposes crw-server on 3000; LightPanda runs in-container on
# 9222 (not published) as the default JS renderer.
# =============================================================================

# Which workspace crate to build + cook. Deliberately narrowed to crw-server
# (with the cdp feature) so we do not compile crw-cli / crw-mcp. MUST be
# identical in the cacher (cook) and builder (final compile) stages so the
# cooked artifacts fingerprint-match.
ARG CARGO_PACKAGES="-p crw-server --features cdp"

# ---- shared aio-base overlay (s6 + lifecycle tooling) -----------------------
# Not pulled into the Rust stages; used as the runtime s6 overlay provider.
# Build the shared diagnostic CLI from reviewed immutable Fleet source.
FROM rust:1.97-bookworm@sha256:606f3248aa86ce49e0b98d9e0bbffde042adeb18982320f97bcc218615de1c99 AS aio-diagnostics
RUN mkdir -p /build && curl -fsSL --retry 3 -o /build/aio.rs https://raw.githubusercontent.com/wgross19/aio-fleet/ddd970056b0ae58112bfbe58e9a42504fb65ed7a/infra/runtime/aio.rs \
    && printf '%s  %s\n' 'd31e4d85af5bc073532772fd09827712f29e902ae1792e48c1b216274c994fa0' '/build/aio.rs' >/build/checksum \
    && sha256sum -c /build/checksum
RUN AIO_PROFILE=fastcrw-aio rustc --edition=2021 -Dwarnings -O -Cstrip=symbols /build/aio.rs -o /build/aio

FROM dub19/aio-base:s6-3.2.1.0@sha256:203e643ac3360e7c0930aa007fcaa0780d69cb068b5ce1bfe55bf1dfa4f36126 AS aio-base

# ---- pinned upstream crw build ----------------------------------------------
FROM rust:1.97-bookworm@sha256:606f3248aa86ce49e0b98d9e0bbffde042adeb18982320f97bcc218615de1c99 AS chef
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# Fleet monitors stable tags on fastcrw/crw and updates CRW_VERSION and
# CRW_TARBALL_SHA256 in one pull request. Reject an archive mismatch.
ARG CRW_VERSION=v0.49.3

# The curl bundle and renderer target Linux AMD64 only.
ARG TARGETARCH
RUN test "$TARGETARCH" = amd64 || { echo "Build with --platform=linux/amd64" >&2; exit 1; }

# Use the pinned cargo-chef to prepare the upstream workspace.
RUN cargo install cargo-chef --locked --version 0.1.77

ENV RUST_TARGET=x86_64-unknown-linux-gnu \
    CARGO_PROFILE_RELEASE_LTO=thin \
    CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16

# Verify the source once for all build stages. Keep the checksum inline
# so the Fleet monitor can read it between releases.
ARG CRW_TARBALL_SHA256=a07087f21b428b1dcfcbb76aa942ab8b8235c3dfb735b8611d9edd85cf1bb16c
RUN set -eux; \
    curl -fsSL -o /tmp/crw.tar.gz \
      "https://github.com/fastcrw/crw/archive/refs/tags/${CRW_VERSION}.tar.gz"; \
    echo "${CRW_TARBALL_SHA256}  /tmp/crw.tar.gz" | sha256sum -c -; \
    mkdir -p /app; \
    tar -C /app -xzf /tmp/crw.tar.gz --strip-components=1; \
    rm -f /tmp/crw.tar.gz

WORKDIR /app

# ---- planner: derive the dependency recipe from the manifests only ----------
FROM chef AS planner
RUN cargo chef prepare --recipe-path /recipe.json

# ---- cacher: compile ONLY the dependency graph (durable cache layer) --------
FROM chef AS cacher
ARG CARGO_PACKAGES
COPY --from=planner /recipe.json /recipe.json
# $CARGO_PACKAGES is intentionally unquoted so it word-splits into cargo args.
RUN set -eux; \
    cargo chef cook --release --target "$RUST_TARGET" \
      $CARGO_PACKAGES \
      --recipe-path /recipe.json

# ---- builder: compile crw-server on top of the cooked deps -------------------
FROM cacher AS builder
ARG CARGO_PACKAGES
# cargo-chef cook replaces workspace sources with dependency-only stubs.
# Restore the real source tree before compiling the application binary.
COPY --from=chef /app/ /app/
RUN set -eux; \
    cargo build --locked --release --target "$RUST_TARGET" \
      $CARGO_PACKAGES; \
    mkdir -p /out; \
    cp "target/${RUST_TARGET}/release/crw-server" /out/crw-server; \
    test -f /out/crw-server

# ---- curl provider: collect /usr/bin/curl + its shared-lib closure ----------
# The runtime is an apt-free debian slim, so curl is copied from the build
# image. We copy the binary plus the transitive .so closure and recreate the
# SONAME symlinks so the dynamic loader can resolve them at runtime.
FROM rust:1.97-bookworm@sha256:606f3248aa86ce49e0b98d9e0bbffde042adeb18982320f97bcc218615de1c99 AS curl-bundle
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN set -eu; \
    mkdir -p /out/usr/bin /out/usr/lib/x86_64-linux-gnu; \
    cp /usr/bin/curl /out/usr/bin/curl; \
    ldd /usr/bin/curl | grep -oE '/[^ ]+\.so[^ ]*' | sort -u | while read -r lib; do \
      real="$(readlink -f "$lib")"; \
      cp "$real" "/out/usr/lib/x86_64-linux-gnu/$(basename "$real")"; \
      if [ "$(basename "$real")" != "$(basename "$lib")" ]; then \
        ln -sf "$(basename "$real")" "/out/usr/lib/x86_64-linux-gnu/$(basename "$lib")"; \
      fi; \
    done

# ---- LightPanda renderer bundle ---------------------------------------------
# Match FastCRW's native setup and Compose renderer. Copy the AMD64 binary only.
FROM lightpanda/browser:1.0.4@sha256:a9d899882899802bc3a6b82622a7ca394f8e1b828452869a0965d2e5097e6116 AS lightpanda

# ---- runtime ----------------------------------------------------------------
FROM debian:bookworm-slim@sha256:7b140f374b289a7c2befc338f42ebe6441b7ea838a042bbd5acbfca6ec875818

# hadolint ignore=DL3002
USER root
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# s6-overlay + aio lifecycle scripts (must land before cont-init harden runs).
COPY --from=aio-base /aio-overlay/ /

# Bundle crw-server, its config defaults, curl (+libs), and LightPanda.
COPY --from=builder /out/crw-server /usr/local/bin/crw-server
COPY --from=builder /app/config.default.toml /app/config.default.toml
# AIO-tailored overrides layered on top of config.default.toml, matching the
# upstream /docker-compose/fastcrw tuning but adapted for the single-container
# image (lightpanda in-container on 127.0.0.1:9222, chrome opt-in, external
# SearXNG via env). This repo copy replaces the upstream compose config because
# the compose hostnames (lightpanda/chrome/searxng) do not resolve in the AIO.
COPY config.docker.toml /app/config.docker.toml
COPY --from=curl-bundle /out/usr/bin/curl /usr/bin/curl
COPY --from=curl-bundle /out/usr/lib/x86_64-linux-gnu/ /usr/lib/x86_64-linux-gnu/
COPY --from=lightpanda /usr/bin/lightpanda /usr/local/bin/lightpanda
# debian:bookworm-slim has no CA bundle. Keep HTTPS clients functional after
# aio-harden post removes only the snakeoil certificate.
COPY --from=chef /etc/ssl/certs/ca-certificates.crt /etc/ssl/certs/ca-certificates.crt

RUN aio-harden pre && \
    groupadd --system appuser && \
    useradd --system --gid appuser --create-home --home-dir /home/appuser --shell /usr/sbin/nologin appuser && \
    mkdir -p /config /data && \
    aio-harden post

COPY --from=aio-diagnostics /build/aio /usr/local/bin/aio
COPY rootfs/ /

RUN find /etc/cont-init.d -type f -exec chmod +x {} \; && \
    find /etc/services.d -type f -name run -exec chmod +x {} \;

VOLUME ["/config", "/data"]

# crw-server resolves config.default.toml relative to the working directory.
WORKDIR /app

# Current template target. Older saved environments may override the listener.
# Only expose the default API port. LightPanda CDP stays internal on 9222.
ENV CRW_SERVER__PORT=3000
EXPOSE 3000

ENV S6_CMD_WAIT_FOR_SERVICES_MAXTIME=300000
ENV S6_BEHAVIOUR_IF_STAGE2_FAILS=2

HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
  CMD port="${CRW_SERVER__PORT:-3000}"; \
      case "$port" in *[!0-9]*|0*|??????*|9222) exit 1 ;; esac; \
      [ "$port" -le 65535 ] && \
      curl -q -fsS --fail-early --max-time 4 --noproxy '*' \
        "http://127.0.0.1:9222/json/version" "http://127.0.0.1:${port}/health" >/dev/null || exit 1

ENTRYPOINT ["/init"]
