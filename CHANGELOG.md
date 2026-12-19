# Changelog

All notable changes to this project will be documented in this file.

## v0.59.0-aio.1 - 2026-12-19

### fastcrw-aio upgrade from v0.39.1-aio.1

Updates the bundled application to v0.59.0. This includes 46 upstream releases.

### Before updating

- **Pause automatic updates.** Before replacing the container, follow the [FastCRW upgrade guide](https://github.com/wgross19/fastcrw-aio/blob/main/docs/upgrading.md). Save your Unraid template, stop the container and back up /config and /data. Restore any anonymous volumes to new host folders and verify the files and both path mappings.
- Saved custom engine lists can prevent startup. Keep your current image, ports and credentials. Test your settings on a copy before switching.
- If recovery is needed, restore the matching data and image together. An older image cannot reverse a database migration.

### Upstream changes

- [v0.40.0](https://github.com/fastcrw/crw/releases/tag/v0.40.0)
- [v0.41.0](https://github.com/fastcrw/crw/releases/tag/v0.41.0) Keep your saved template and compare configuration options.
- [v0.42.0](https://github.com/fastcrw/crw/releases/tag/v0.42.0)
- [v0.42.1](https://github.com/fastcrw/crw/releases/tag/v0.42.1)
- [v0.43.0](https://github.com/fastcrw/crw/releases/tag/v0.43.0)
- [v0.43.1](https://github.com/fastcrw/crw/releases/tag/v0.43.1)
- [v0.43.2](https://github.com/fastcrw/crw/releases/tag/v0.43.2)
- [v0.44.0](https://github.com/fastcrw/crw/releases/tag/v0.44.0)
- [v0.44.1](https://github.com/fastcrw/crw/releases/tag/v0.44.1)
- [v0.44.2](https://github.com/fastcrw/crw/releases/tag/v0.44.2)
- [v0.44.3](https://github.com/fastcrw/crw/releases/tag/v0.44.3)
- [v0.45.0](https://github.com/fastcrw/crw/releases/tag/v0.45.0)
- [v0.45.1](https://github.com/fastcrw/crw/releases/tag/v0.45.1)
- [v0.46.0](https://github.com/fastcrw/crw/releases/tag/v0.46.0)
- [v0.46.1](https://github.com/fastcrw/crw/releases/tag/v0.46.1)
- [v0.46.2](https://github.com/fastcrw/crw/releases/tag/v0.46.2)
- [v0.46.3](https://github.com/fastcrw/crw/releases/tag/v0.46.3)
- [v0.47.0](https://github.com/fastcrw/crw/releases/tag/v0.47.0)
- [v0.47.1](https://github.com/fastcrw/crw/releases/tag/v0.47.1)
- [v0.48.0](https://github.com/fastcrw/crw/releases/tag/v0.48.0)
- [v0.49.0](https://github.com/fastcrw/crw/releases/tag/v0.49.0)
- [v0.49.1](https://github.com/fastcrw/crw/releases/tag/v0.49.1)
- [v0.49.2](https://github.com/fastcrw/crw/releases/tag/v0.49.2)
- [v0.49.3](https://github.com/fastcrw/crw/releases/tag/v0.49.3)
- [v0.49.4](https://github.com/fastcrw/crw/releases/tag/v0.49.4)
- [v0.49.5](https://github.com/fastcrw/crw/releases/tag/v0.49.5) Verify port mappings and client URLs.
- [v0.50.0](https://github.com/fastcrw/crw/releases/tag/v0.50.0)
- [v0.50.1](https://github.com/fastcrw/crw/releases/tag/v0.50.1)
- [v0.51.0](https://github.com/fastcrw/crw/releases/tag/v0.51.0)
- [v0.52.0](https://github.com/fastcrw/crw/releases/tag/v0.52.0)
- [v0.53.0](https://github.com/fastcrw/crw/releases/tag/v0.53.0)
- [v0.53.1](https://github.com/fastcrw/crw/releases/tag/v0.53.1)
- [v0.54.0](https://github.com/fastcrw/crw/releases/tag/v0.54.0)
- [v0.54.1](https://github.com/fastcrw/crw/releases/tag/v0.54.1)
- [v0.55.0](https://github.com/fastcrw/crw/releases/tag/v0.55.0) Keep your saved template and compare configuration options. Check container settings and persistent storage.
- [v0.55.1](https://github.com/fastcrw/crw/releases/tag/v0.55.1)
- [v0.55.2](https://github.com/fastcrw/crw/releases/tag/v0.55.2)
- [v0.55.3](https://github.com/fastcrw/crw/releases/tag/v0.55.3)
- [v0.55.4](https://github.com/fastcrw/crw/releases/tag/v0.55.4)
- [v0.56.0](https://github.com/fastcrw/crw/releases/tag/v0.56.0)
- [v0.56.1](https://github.com/fastcrw/crw/releases/tag/v0.56.1)
- [v0.56.2](https://github.com/fastcrw/crw/releases/tag/v0.56.2)
- [v0.56.3](https://github.com/fastcrw/crw/releases/tag/v0.56.3)
- [v0.57.0](https://github.com/fastcrw/crw/releases/tag/v0.57.0)
- [v0.58.0](https://github.com/fastcrw/crw/releases/tag/v0.58.0)
- [v0.59.0](https://github.com/fastcrw/crw/releases/tag/v0.59.0)

[Selected source](https://github.com/fastcrw/crw/commit/af3ef0688750f68fd6446fd752899935484f33de)

## v0.39.1-aio.1 - 2026-11-04

### Maintenance

- Bump crw to v0.39.1 (#43)

## v0.37.2-aio.1 - 2026-10-08

### Maintenance

- Bump crw to v0.37.2 (#29)

## v0.33.0-aio.1 - 2026-09-04

### Documentation

- Add Upgrades section with trust-boundary honesty (#4)

- Value-first Overview from fastcrw.com product story

- Add fastCRW agent-skill wiring to Overview

### Features

- ARG-ify tarball sha pin for monitor-driven upgrades (#3)

### Fixes

- Drop list-type engine env fields that crash-loop crw-server

### Maintenance

- Prune stale worktrees + remove disposable venvs

- Bump crw to v0.33.0 (#2)

### Refactors

- API-port-only field map, no web-UI wording

### style

- Optimize official fastcrw images

## v0.31.0-aio.1 - 2026-08-24

### Build

- Dockerfile builds crw-server v0.31.0 + LightPanda + s6

### Documentation

- Replace template README with fastcrw product docs

### Features

- S6 crw-server + lightpanda services and cont-init runtime config

- Bundle AIO-tailored config.docker.toml matching /docker-compose/fastcrw

- Author fastcrw-aio.xml defaults and advanced toggles

- Register fastcrw-aio for aio-fleet (dub19 image, us/crw monitor)

### Fixes

- Make fastcrw-aio trunk checks pass

- Restore sources and CA bundle in runtime image

- Use Docker Hub base namespace

- Pin published aio-base digest

### Maintenance

- Bootstrap Unraid App Factory framework

- Rename Unraid template to fastcrw-aio.xml

### Tests

- Allow full image build in integration gate

- Use publish image tag in integration smoke

### release

- Enable fastcrw catalog sync

## v0.1.3 - 2026-06-18

### Build

- Consume shared aio-base overlay

### Fixes

- Remove starter apt dependency

## v0.1.2 - 2026-05-20

### Documentation

- Document Fleetbot commit verification

## v0.1.1 - 2026-05-10

### Fixes

- Bound starter app connections
- Format starter app regression test

## v0.1.0 - 2026-05-05

### Build

- Harden apt package installs

### CI

- Gate publishes on template tests and CI
- Optimize pytest gating and Trunk uploads
- Simplify template workflow defaults
- Simplify template workflow graph
- Replace blocked sync action
- Skip unsupported dependency review
- Install template validation deps
- Capture integration diagnostics on pytest failure
- Remove automation flag and align release flow
- Standardize fleet tool configuration
- Consume shared fleet plugin config
- Pin releases to target commits
- Consolidate pytest workflow steps
- Use shared AIO workflows (#21)
- Pin shared validation policy
- Use shared AIO workflows
- Sync workflow path filters
- Sync catalog publication state
- Pin publish helper workflow fix
- Pin Docker Hub primary workflow
- Pin control-plane workflow foundation

### Dependency Updates

- Update pytest and trunk analytics uploader
- Update non-major infrastructure updates

### Documentation

- Add repository guidance
- Document central app test dependencies

### Features

- Add git-cliff release workflow
- Align fleet scaffold with current standards
- Support suite components
- Expose manual publish targets

### Fixes

- Tighten changelog spacing
- Make releases manual and gate heavy workflows
- Harden manual publish workflow
- Make derived repo validator portable
- Use workflow file selector for CI checks
- Classify local action changes
- Fail fast on init errors
- Avoid template-only integration runs
- Sync shared validation and trunk cleanup
- Sync release shim path fallback
- Prefer Docker Hub image metadata

### Maintenance

- Sync shared repository boilerplate
- Move shared automation to aio-fleet
- Declare aio-fleet ownership

### Other Changes

- Initialize reusable Unraid AIO template
- Refine public template docs and checklists
- Harden template workflows, upstream tracking, and maintenance policy
- Standardize template community defaults
- Consolidate CI workflows
- Fix awesome-unraid sync for protected main
- Simplify template sync defaults
- Merge branch 'main' into codex/template-rollup
- Merge branch 'main' into codex/fix-awesome-unraid-sync-prs
- Add Unraid support thread template
- Merge branch 'main' into codex/add-support-thread-template
- Switch template CI to pytest and integration tests
- Harden template CI, runtime, and XML tooling
- Merge branch 'main' into codex/release-target-immutability

### Refactors

- Use shared derived repo validation
- Use shared release helper shim
- Remove legacy shared contract tests

### Tests

- Use docker volumes for runtime persistence
- Cover action and container contracts
- Use shared runtime contract helpers

<!-- generated by git-cliff -->
