# Tracking FastCRW

[The package manifest](../.aio-fleet.yml) declares a stable GitHub tag monitor for [fastcrw/crw](https://github.com/fastcrw/crw/tags). Fleet opens a pull request to change `CRW_VERSION` and `CRW_TARBALL_SHA256` in the [Dockerfile](../Dockerfile). The monitor checks the archive checksum. Verify a source change against the whole archive before a build. Rehearse the saved listener, historical engine fields and writable directories independently of a version bump.

The upstream project moved from `us/crw` to `fastcrw/crw`. The GitHub repository ID is `1171030160`. For the next update, verify the tag commit and archive from the current owner. Keep the existing version and checksum together until a new version is approved. A repository move alone requires no change to saved settings.

Change the monitor in [Fleet](https://github.com/wgross19/aio-fleet/blob/main/fleet.yml) first and export the app manifest. Review the signed diff, release notes, architecture support and changes affecting the [saved configuration](upgrading.md). A proposed update is not a published version.

With sibling checkouts, run this from the Fleet root.

```sh
uv run aio-fleet validate-repo --repo fastcrw-aio --repo-path ../fastcrw-aio
```

Run the unit and integration suites listed in the manifest in the app checkout. Follow the [release checklist](release-checklist.md) before promotion.
