# FastCRW AIO maintainer instructions

This repository owns the FastCRW wrapper, Dockerfile, rootfs, source XML, application tests and user documentation. [Fleet](https://github.com/wgross19/aio-fleet/blob/main/fleet.yml) owns shared validation, release, upstream and distribution policy. Export [.aio-fleet.yml](.aio-fleet.yml) from Fleet when its inputs change.

## Working on the package

- Keep `CRW_VERSION` and `CRW_TARBALL_SHA256` verified in the [Dockerfile](Dockerfile). Preserve the [Dockerfile security tests](tests/test_dockerfile_policy.py) and central security policy.
- Keep `/config` and `/data` writable and separate. A historical Docker volume declaration does not establish host persistence. Preserve custom port mappings, authentication keys and SearXNG settings. Keep LightPanda internal and treat SearXNG as an external service.
- Test the [two-mount restore](docs/upgrading.md#restore-and-compare) on a disposable copy. Include dotfiles, numeric ownership, interrupted copies and rollback. Preserve divergent TOML. Require a deliberate choice before using bundled defaults or a separate native `CRW_CONFIG`.
- Consider the saved Unraid template an existing user interface. Compare old settings with the [source XML](fastcrw-aio.xml) and [catalog XML](https://github.com/wgross19/awesome-unraid/blob/main/fastcrw-aio.xml). Keep names, targets, modes, protocols and secret masking compatible.
- Update the [README](README.md) and [upgrade guide](docs/upgrading.md) together when user behavior changes. Distinguish public images from source builds. Describe any manual steps and recovery limits. Keep credentials, actual templates, data and private logs out of examples and issues.

## Before merging or publishing

Use signed commits, Conventional Commit titles and pull requests against protected `main`. Follow [the release checklist](docs/release-checklist.md), including integration tests on Linux AMD64. Check [Fleet's required producer](https://github.com/wgross19/aio-fleet/blob/main/docs/required-checks.md) on the exact PR head. A successful PR does not authorize a registry or catalog update.

Verify the internal listener, Docker health and client requests through a custom host port. Test a known scrape, JavaScript rendering, authenticated search with two keys, rejection without a valid key and recovery of both anonymous volumes. Reject unsupported custom engine lists before changing settings.

Keep formal changelogs release-driven. Let Fleet generate the date-first XML `<Changes>` block. Check `Project`, `Support`, `TemplateURL`, `ReadMe`, `Icon`, `Overview` and `Category` against the released package. Sync the catalog only after the [release requirements](docs/releases.md) are met.

## Code Review Rules

Report concrete regressions introduced by the diff. Point to the changed line, describe the affected scenario and explain the impact. Distinguish repository evidence from live Unraid testing.

- Flag upgrades or restores that collapse `/config` and `/data`, miss hidden files or lose ownership after an interrupted copy. Preserve divergent TOML until the operator explicitly chooses a configuration.
- Check saved host ports, authentication keys and SearXNG settings through recreation. Flag paths that bypass authentication, expose LightPanda or silently reset custom search settings.
- Trace `CRW_VERSION` and `CRW_TARBALL_SHA256` to the extracted source. Flag paths that accept different bytes on retry or proceed after verification failure.
