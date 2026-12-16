# FastCRW release checklist

Record evidence against the exact source revision, image digests and template revision. Keep private configuration and test data out of public records.

## Pull request

- [ ] Review [upstream pins](upstream-tracking.md), [manifest](../.aio-fleet.yml) and [repository controls](repo-settings.md). Verify the signed head, required check and integration results.
- [ ] Validate [source XML](../fastcrw-aio.xml) with Fleet. Compare its image, icon, support, project and template URLs with [the listing](https://github.com/wgross19/awesome-unraid/blob/main/fastcrw-aio.xml). Check the [README](../README.md), [update instructions](upgrading.md), advanced settings and test assertions against actual behavior.
- [ ] On a release PR, confirm the generated XML changes and [changelog](../CHANGELOG.md) agree. A documentation correction alone needs no version bump.

## Before changing a public tag

- [ ] Confirm the [active release route](https://github.com/wgross19/aio-fleet/blob/main/production.json) and its required evidence, custody, recovery and approvals. Stop on missing proof or a changed digest.
- [ ] Test a fresh install and upgrades with populated copies from the prior two stable images and any later shipped digest. Exercise [saved settings](https://github.com/wgross19/aio-fleet/blob/main/docs/saved-templates.md) and custom host mappings on Linux AMD64. Record any missing platform coverage. Do not substitute a rebuilt image for a promoted digest.
- [ ] Verify the internal listener, Docker health and client requests through a custom host port. Test a known scrape, JavaScript rendering, authenticated search with two keys, and recovery of both anonymous volumes. Reject unsupported custom engine lists before rewriting settings.
- [ ] Recover `/config` and `/data` with the previous image on separate storage. Confirm persistence after recreation. Document limitations and block unattended updates on unsupported paths.

## After approval

- [ ] Verify Docker Hub and GHCR manifests, platform digests and the release record. Confirm the user-visible pull works.
- [ ] Review the catalog PR for `fastcrw-aio.xml` and `icons/fastcrw-aio.png`. Check the primary Community Applications feed against the merged files. Confirm a new install and a saved-template update independently.
