# Updating FastCRW on Unraid

**Pause automatic updates before replacing an older container.** Even a v2 template can omit both effective Path entries. Docker may have created anonymous volumes. A replacement can start successfully on empty storage while the originals are still on disk. Adding the new paths alone does not transfer any files.

## Identify the installation

1. Check the [release notes](https://github.com/wgross19/fastcrw-aio/releases) for your AMD64 upgrade path. GitHub releases include `v0.31.0-aio.1`, `v0.33.0-aio.1`, `v0.37.2-aio.1` and `v0.39.1-aio.1`. Some older versions lack a matching registry tag. Verify that you can restore the exact old image before updating. The [later manual build](https://github.com/wgross19/aio-fleet/actions/runs/46276840237) used `sha-d506388b408ba22175208f81cd8850c4d5f234dd`. Identify the running image by digest. Keep the working image if your path is unverified.
2. Save a private copy of your [saved template](https://docs.unraid.net/unraid-os/troubleshooting/common-issues/docker-troubleshooting/#reinstalling-docker-applications) from the boot device, including credentials, advanced options and extra parameters. Include any separate environment files or custom configuration. The catalog XML cannot restore your choices.
3. Run these commands in the Unraid terminal with your actual container name. Keep the results private. Record the image ID, repository digests, volume names, source folders, write access and host ports. Preserve the old image locally and verify it is available for recovery.

```bash
name=fastcrw-aio
docker inspect --format '{{.Config.Image}} {{.Image}}' "$name"
docker image inspect --format '{{json .RepoDigests}}' "$(docker inspect --format '{{.Image}}' "$name")"
docker inspect --format '{{range .Mounts}}{{println .Destination .Type .Source .RW}}{{if eq .Type "volume"}}{{println .Name}}{{end}}{{end}}' "$name"
docker port "$name"
```

| Actual storage                                                                 | Action before applying changes                                                                                                                    |
| ------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| Two distinct writable `bind` mounts                                            | Back up both and keep the existing paths.                                                                                                         |
| One or two `volume` mounts, including anonymous volumes                        | Keep the old container. Copy both targets and add explicit mappings for the volumes after verification.                                           |
| Missing, nested, overlapping, unexpected or read-only mounts, or missing files | Stop. Locate the original data and confirm the layout before proceeding. Do not remove the container, prune volumes or map empty folders over it. |

## Check saved settings

- Check [custom settings and renderer connections](power-user.md). Set the full file name for any custom configuration. An inaccessible, empty or comment-only file stops startup. Check that the API keys field actually contains keys if you intend to require authentication. An override consisting of spaces, commas or an empty JSON array stops startup. Keep test-only network overrides off.
- Preserve the exact keys, search URL, renderer, host port and other overrides. In early templates **Web UI Port** controlled the host mapping and **API Port** was the `CRW_SERVER__PORT` variable. Check the target and type. A saved `8080:3311` needs a listener on `3311`. To use the new template's container port, remove that override and map `8080:3000` together. Never publish LightPanda's `9222`.
- Check both [legacy engine fields](../README.md#older-saved-templates). Only blank, absent or exact historical defaults can use the compatibility behavior. A custom list needs an explicit choice. Retain the original template and image. Only if you accept the bundled lists, remove both variables on the test copy and verify the results before changing the saved installation.
- Preserve `/config/aio/crw-runtime.toml` and any `CRW_CONFIG` file. Older builds can regenerate the runtime file on startup. If it was edited, review [custom settings](power-user.md) before starting **either** image on a copy.

## Back up both mounts

Pause clients, stop the container on the **Docker** tab and stop other writers. Leave Docker running. Use the same root Bash session throughout. Choose an **unused** absolute directory under a trusted, existing private parent outside both sources. Ensure space for two copies plus each restore. These commands use [Docker's archive copy](https://docs.docker.com/reference/cli/docker/container/cp/) on the stopped container, including hidden entries. Stream both reads as archives. A direct copy to a directory can change ownership even with `-a`. If your data depends on ACLs, extended attributes or other special filesystem features, use a backup method proven to preserve them before continuing.

```bash
backup=/mnt/user/backups/fastcrw-before-update
(
  set -euo pipefail
  umask 077
  identity='{{.State.Status}} {{.Id}} {{.State.StartedAt}}'
  before=$(docker inspect -f "$identity" "$name")
  test "${before%% *}" = exited
  mkdir -m 700 -- "$backup"
  mkdir -- "$backup/check"
  for part in config data
  do
    docker cp -a "$name:/$part" - > "$backup/$part.tar"
    docker cp -a "$name:/$part" - | tar --numeric-owner -xpkf - -C "$backup/check"
    test -d "$backup/check/$part"
  done
  test "$(docker inspect -f "$identity" "$name")" = "$before"
  cd "$backup"
  sha256sum config.tar data.tar > SHA256SUMS
  sha256sum -c SHA256SUMS
  echo "Both archives captured"
)
```

Require both checks and the final message. Preserve this directory, its checksum list and your private template independently. Keep the originals stopped throughout the copy and cutover. If anything writes to them, repeat the backup in a new location.

## Restore and compare

Choose a **new** destination each time, outside the original folders and backup. The parent must already exist and be private. Use only the trusted backup you just made. Recompute both archive hashes and require an exact match with the complete checksum list before extracting. The second read in `check` allows a two-way comparison of contents, names, permissions, owners, groups and links. The `-n` flag makes both rsync checks read-only.

```bash
dest=/mnt/user/appdata/fastcrw-rehearsal
(
  set -euo pipefail
  umask 077
  (cd "$backup" && sha256sum config.tar data.tar | cmp -s SHA256SUMS -)
  mkdir -m 700 -- "$dest"
  for part in config data
  do
    tar --numeric-owner -xpkf "$backup/$part.tar" -C "$dest"
    src="$backup/check/$part"
    dst="$dest/$part"
    test -d "$src" && test -d "$dst" || exit 1
    changes=$(rsync -aHnci --numeric-ids "$src/" "$dst/")
    test -z "$changes"
    changes=$(rsync -aHnci --numeric-ids "$dst/" "$src/")
    test -z "$changes"
  done
  echo "Both directories verified"
)
```

**Stop unless you see “Both directories verified”.** Check for expected files in both folders. An interrupted copy, existing destination, checksum failure or any difference requires investigation. Leave partial folders unmounted. Retry from a verified backup with a different, unused destination. Never merge a retry into a partial tree.

## Rehearse, apply and verify

1. Test the old image with its saved settings on an isolated restore. Use a separate name and unused host port, with no real clients or access to the original storage. Then exercise the target image on a separate copy. Repeat the checks below after recreating it with the same paths. Keep rehearsal files separate.
2. For volume migration, repeat **Restore and compare** with a fresh `dest` for production, for example `/mnt/user/appdata/fastcrw-recovered`. Keep existing verified bind mounts. For each former volume, use its corresponding verified subfolder under this new destination.
3. On **Docker → fastcrw-aio → Edit**, select the tested image in **Repository**. Use **Add another Path, Port, Variable, Label or Device → Path** for each missing mapping. Set container path `/config` to the verified `config` folder and `/data` to the verified `data` folder. Select read/write. Check there is exactly one mapping per target, including extra parameters. Review saved variables and port mappings again, then **Apply**. Do not reinstall from Apps to obtain a field.
4. Repeat the inspection commands. Confirm the expected image, both writable binds, hidden files and ownership. Check Docker health, [AIO diagnostics](../README.md#local-diagnostics) where available, and `/health` through the actual host port. Test a known static scrape, a page with a JavaScript-only result and search through your SearXNG service. If authentication is enabled, verify each key separately and expect HTTP 401 for missing and incorrect keys on a protected request. Restart and check again before resuming clients.

## If the upgrade fails

Stop the replacement and keep clients paused. Preserve its data separately, especially new writes that would be lost on rollback. Reconcile those writes before reopening access. Repeat **Restore and compare** in another unused directory using the original backup. Restore the saved settings and recorded working image by digest, mapping **both** targets to these clean pre-update copies. Confirm the exact image ID, mounts, keys, listener and client checks again. Keep the backup and old volumes until recovery is proven.

For [support](https://github.com/wgross19/fastcrw-aio/issues), share only image versions, storage types, architecture and redacted failures.

## What has been tested

An [AMD64 rehearsal](https://github.com/wgross19/aio-fleet/actions/runs/49492976074) exercised replacements of `v0.37.2-aio.1` and `v0.39.1-aio.1` using a local test build. A [saved-settings replay](https://github.com/wgross19/aio-fleet/actions/runs/49691916235) checked five XML revisions on builds pinned to v0.49.3 and v0.56.2. These results cover specific fixtures. Check release-specific evidence for your actual image, saved-template update and rollback path.
