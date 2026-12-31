# FastCRW release checklist

Record evidence against the exact source revision, image digests and template revision. Keep private configuration and test data out of public records.

## Pull request

- [ ] Review [upstream pins](upstream-tracking.md), [manifest](../.aio-fleet.yml) and [repository controls](repo-settings.md). Verify the signed head, required check and integration results.
- [ ] Validate [source XML](../fastcrw-aio.xml) with Fleet. Compare its image, icon, support, project and template URLs with [the listing](https://github.com/wgross19/awesome-unraid/blob/main/fastcrw-aio.xml). Check the [README](../README.md), [update instructions](upgrading.md), advanced settings and test assertions against actual behavior.
- [ ] On a release PR, confirm the generated XML changes and [changelog](../CHANGELOG.md) agree. A documentation correction alone needs no version bump.

## Before changing a public tag

- [ ] Confirm the [active release route](https://github.com/wgross19/aio-fleet/blob/main/production.json) and its required evidence, custody, recovery and approvals. Stop on missing proof or a changed digest.
- [ ] Reconcile both public registries, including SHA-only shipments, with GitHub release history. Test a fresh install and populated upgrades from each distinct predecessor on Linux AMD64. Identify missing images and recovery-only paths explicitly. Promote only the exact tested artifacts.
- [ ] Replay both historical [saved layouts](https://github.com/wgross19/aio-fleet/blob/main/docs/saved-templates.md) and the two added v2 Path fields. Check blank, default and custom overrides. Refuse unsupported lists and preserve divergent TOML. Record actual Docker Manager results separately from fixture tests.
- [ ] Verify the internal listener, renderer isolation, Docker health, AIO diagnostics and requests through a custom host port. Test static and JavaScript scrapes, search with two keys against external SearXNG and rejection of missing and invalid keys. Measure concurrent requests, memory and CPU.
- [ ] [Restore both anonymous volumes](upgrading.md#restore-and-compare) to explicit mounts. Compare hidden files, owner IDs, modes and content. Interrupt after one copy, reject a nonempty retry and verify recovery to fresh folders. Recreate and check new writes, then roll back with the exact previous image, original credentials and matching independent restore. Block unattended updates on unsupported paths.

## After approval

- [ ] Verify Docker Hub and GHCR manifests, platform digests and the release record. Confirm the user-visible pull works.
- [ ] Review the catalog PR for `fastcrw-aio.xml` and `icons/fastcrw-aio.png`. Check the primary Community Applications feed against the merged files. Confirm a new install and a saved-template update independently.

## Qualification scope

Test both persisted paths and anonymous-volume recovery, TOML precedence, custom ports, rendering, key isolation and search. Keep database and vector migration cases out of this profile unless the product adds those dependencies. Follow the [Fleet procedure](https://github.com/wgross19/aio-fleet/blob/main/docs/production.md) in force. Unknown changes require full coverage. Recheck delivery after catalog lag without rebuilding the image.
