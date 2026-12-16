# Updating FastCRW on Unraid

**Check the two storage mounts before clicking Update.** An older v2 template can list legacy volumes without creating the two host mappings. A container restart can appear fine even when a replacement container would attach empty storage.

## Before changing the container

1. Review [the published releases](https://github.com/wgross19/fastcrw-aio/releases) and the [catalog template](https://github.com/wgross19/awesome-unraid/blob/main/fastcrw-aio.xml). Check your starting version, platform, intended destination and any required intermediate step. A change on `main`, a new XML file or a successful build alone cannot establish that this upgrade is supported. If your path is unclear, keep the working image.
2. Save your Unraid template privately, including the selected repository, port mappings, paths and credentials. Record the running image and its repository digests. A rolling `latest` can move independently of the last formal release. Use your container name if you renamed it.

```bash
name=fastcrw-aio
docker inspect --format '{{.Config.Image}} {{.Image}}' "$name"
docker image inspect --format '{{json .RepoDigests}}' "$(docker inspect --format '{{.Image}}' "$name")"
docker inspect --format '{{range .Mounts}}{{println .Destination .Type .Source .RW}}{{end}}' "$name"
docker port "$name"
```

Keep these results private. If there is no repository digest, preserve a usable local image copy before updating. Keep your existing backup and old image until you have tested the upgraded installation. See [Unraid's container settings](https://docs.unraid.net/unraid-os/using-unraid-to/run-docker-containers/managing-and-customizing-containers/) and [saved template recovery](https://docs.unraid.net/unraid-os/troubleshooting/common-issues/docker-troubleshooting/).

## Preserve configuration and data

| What the mount check shows                                                           | Next step                                                                                                                                                                                                           |
| ------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Both `/config` and `/data` are `bind` mounts with the intended writable host folders | Keep both mappings. Back up both folders while the container is stopped.                                                                                                                                            |
| Either target is a `volume` or missing                                               | Keep the old container and volumes. Stop it, then follow the [copy and mapping procedure](../README.md#existing-installations). Verify the copy, including hidden files and ownership, before applying any changes. |
| A mount points to an unexpected path, or the original files cannot be located        | Stop. Do not mount an empty directory over the target, remove the container or prune any Docker volume.                                                                                                             |

Keep your API keys, renderer settings and SearXNG URL. A host port can differ from the internal listener. A legacy `CRW_SERVER__PORT` setting must agree with the container side of the port mapping. The new template targets `3000`. Keep `9222` private for LightPanda.

If your saved template contains `CRW_SEARCH__GITHUB_ENGINES` or `CRW_SEARCH__RESEARCH_ENGINES`, check the [compatibility notes](../README.md#older-saved-templates). A custom engine list requires a decision before upgrading. Preserve it and your existing image unless you have explicitly tested the bundled defaults.

## Apply an eligible update

1. Test first with an isolated copy of your data and the original settings. Use separate host paths and ports. Do not let the test instance serve real clients or write to the original shares. Avoid concurrent writers.
2. On the **Docker** tab, choose the update for **fastcrw-aio** only after verifying the intended image. For a specific supported tag or registry digest, edit **Repository** on the existing container and review the mappings before applying. Keep custom host ports. Do not reinstall from Apps to acquire a new field.
3. Verify the resulting image and mounts with the same commands. Check logs and the application checks below before letting clients resume. Stop if the expected data is missing, the app looks newly initialized or a credential has changed unexpectedly.

## Prove it works

Check `/health` through your normal host port. Run a known scrape, a JavaScript-rendered request and a search using your configured backend. If API authentication was enabled, verify an authorized call succeeds and an unauthorized one is rejected. Restart and check that the expected files in both directories are still present.

## If the upgrade fails

Stop the replacement. Use the recorded working image, original settings and verified pre-update copies in separate folders. Match the internal listener, confirm both mounts and rerun the same client checks. Keep old volumes until recovery is proven. For [support](https://github.com/wgross19/fastcrw-aio/issues) send image versions, storage **types**, architecture and redacted errors only.

## What has been tested

An [AMD64 rehearsal](https://github.com/wgross19/aio-fleet/actions/runs/49492976074) exercised replacements of `v0.37.2-aio.1` and `v0.39.1-aio.1` using a local test build. A [saved-settings replay](https://github.com/wgross19/aio-fleet/actions/runs/49691916235) checked five XML revisions on builds pinned to v0.49.3 and v0.56.2, including a nonstandard port, two API keys and safe refusal of custom lists. Check release-specific evidence before assuming these results apply to a different digest or an actual DockerMan upgrade.
