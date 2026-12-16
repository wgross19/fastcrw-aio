# fastcrw-aio

![fastcrw](assets/fastcrw-banner.png)

[fastCRW](https://github.com/us/crw) as one Unraid container. fastCRW is a Rust-native, Firecrawl-compatible search, scrape, crawl, map, and extract backend.

`fastcrw-aio` runs one s6-supervised image:

- `crw-server` on port `3000`
- Bundled LightPanda on internal port `9222`
- External SearXNG for Search and Research
- No bundled LLM. Hermes is the summary and answer layer.

Point Hermes or any Firecrawl SDK at `http://<lan>:3000`.

**Already installed?** [Check your storage before updating](docs/upgrading.md). Some saved templates have no host mappings for `/config` and `/data`. Recreating the container with empty directories can hide your files.

For a new installation, start with [Community Applications](https://github.com/wgross19/awesome-unraid/blob/main/fastcrw-aio.xml). The [source XML](fastcrw-aio.xml) can contain fields ahead of the published listing. A template marked `version="2"` can still lack those mappings.

## What it provides

- Scrape: `/v1/scrape` and `/v2/scrape`
- Crawl: `/v1/crawl` and `/v2/crawl`
- Map: `/v1/map` and `/v2/map`
- Extract: `/v1/extract` and `/v2/extract`
- Batch scrape: `/v1/batch/scrape` and `/v2/batch/scrape`
- Parse: `/v2/parse`
- Search: `/v1/search` and `/v2/search`
- Health: `/health`
- MCP: `/mcp` on the API port
- OpenAPI docs: `/openapi.json`

Use the API, MCP or OpenAPI endpoints on the mapped port. There is no separate management UI.

## Search and research

fastCRW does not bundle SearXNG.

Set `CRW_SEARCH__SEARXNG_URL` to an external SearXNG instance with its JSON API enabled.
Search and research need this setting. Scrape, crawl, map, extract, and parse work without it.

Recommended SearXNG engines:

- Web search engines
- `arxiv`
- `crossref`
- `google scholar`
- `semantic scholar`
- `github`

Optional advanced fields control OpenAlex, Semantic Scholar, the renderer memory limit and API access.

## First boot

1. In **Apps**, find **fastcrw-aio** and review the template. Use an AMD64 host.
2. Check for **Path** entries with targets `/config` and `/data`. For a **new, empty install** add either missing entry in the container editor using **Add another Path, Port, Variable, Label or Device**. Choose **Path**, use read/write mode and give each target a separate, persistent host folder. The table shows suggested locations.
3. Set `CRW_SEARCH__SEARXNG_URL` to a reachable SearXNG service if you use search or research. Keep the internal port at `3000`. Choose an unused host port.
4. Apply, then check `http://<server>:<host-port>/health` and a known request from the client. Use the host port in your client.

| Container path | Suggested host directory               | Contents                   |
| -------------- | -------------------------------------- | -------------------------- |
| `/config`      | `/mnt/user/appdata/fastcrw-aio/config` | Generated runtime settings |
| `/data`        | `/mnt/user/appdata/fastcrw-aio/data`   | Application files          |

The wrapper regenerates `/config/aio/crw-runtime.toml` on startup. Set options in the template. Give each instance its own writable folders.

### Existing installations

Some older v2 templates listed volumes only in the legacy XML section. An image update can reuse your saved settings without adding the new path fields. Before recreating the container, inspect its actual mounts in the Unraid terminal. Substitute your instance name if you renamed it.

```bash
docker inspect --format '{{range .Mounts}}{{println .Destination .Type .Source}}{{end}}' fastcrw-aio
```

- If both destinations use the intended bind mounts, keep your paths. No change is needed.
- If a destination uses a Docker volume or is absent, preserve the original container and volume. Stop the container before copying. Copy the contents of each affected directory to a **new empty** host directory with permissions preserved. For example, use `docker cp -a fastcrw-aio:/data/. /mnt/user/appdata/fastcrw-aio/data/` for an empty data directory. Repeat for `/config` if needed.
- Verify the copy and keep a separate backup. In the saved template, add only the missing Path mappings, using the verified directories and read/write access. Apply and verify the mounts again, then check `/health` and your files. Never prune the old volumes during migration.

A new empty host mount can hide existing files. If you cannot locate the original contents, stop before applying changes and ask for help. Remove local paths and credentials from support reports.

## Image

- Docker Hub: [dub19/fastcrw-aio](https://hub.docker.com/r/dub19/fastcrw-aio)
- GHCR: [ghcr.io/wgross19/fastcrw-aio](https://github.com/users/wgross19/packages/container/package/fastcrw-aio)
- The [Dockerfile](Dockerfile) pins the source build with `CRW_VERSION` and `CRW_TARBALL_SHA256`. Check [release notes](https://github.com/wgross19/fastcrw-aio/releases) and the image digest separately. A rolling tag may refer to a later manual build.
- Platform: `linux/amd64`

## Configuration

Core fields:

- `CRW_SEARCH__SEARXNG_URL`, external SearXNG URL (e.g. `http://192.168.1.100:8080`)
- `CRW_RENDERER__MODE`, default `auto`

The current Unraid template maps the host **API Port** to container port `3000`. Change only the host port for a new install. `CRW_MEM_LIMIT` defaults to `2g`.

Advanced fields are optional and hidden in the Unraid template.

LightPanda is the default JavaScript renderer. Chrome is not bundled. An external Chrome CDP endpoint remains optional.

## Existing Compose stack

If you already use Compose, keep that stack intact while you rehearse on a copy with separate storage and ports. Record its settings and compare the service boundaries in the [advanced guide](docs/power-user.md) before switching clients.

## Upgrades

Follow the [update and rollback steps](docs/upgrading.md) before clicking **Update**. Keep an existing working image if your saved settings require an untested migration.

Check the [published versions and notes](https://github.com/wgross19/fastcrw-aio/releases) before updating. Confirm that the image tag in Unraid tracks the intended release and preserve your API keys, SearXNG settings and port. Follow the storage instructions above before recreating an older container. Verify `/health` and a known scrape after the update.

The Factory checks the pinned upstream archive against its SHA-256 during the build. This detects changed bytes. A merged source change alone does not prove a new image has been published or distributed through Community Applications.

### Older saved templates

Before recreating the container, back up your saved settings privately and verify the storage mappings above. The following rules describe [the source wrapper](rootfs/etc/cont-init.d/01-crw-config.sh). Confirm your target release includes this behavior before relying on it.

- Old search engine fields can be absent, empty or set to the exact original text. The wrapper drops those strings before starting the server so it reads the bundled engine lists. The original `CRW_SEARCH__GITHUB_ENGINES` value was `github`. The original `CRW_SEARCH__RESEARCH_ENGINES` value was `arxiv,crossref,google scholar,semantic scholar`.
- A custom list stops startup before the wrapper rewrites its runtime configuration. If the bundled lists are acceptable, remove both old engine fields from the saved template and reapply. Otherwise keep the previous image and settings until you can migrate your custom lists. Leave the API keys and SearXNG URL in place.
- A saved `CRW_SERVER__PORT` override changes the single internal API listener and the Docker health check. Use decimal ports 1–65535 without leading zeros. Port 9222 belongs to LightPanda. With an internal override of `3311`, an existing mapping such as `8080:3311` still serves clients on host port `8080`. Docker health checks cannot detect a mismatched host mapping.
- The current template always targets `3000`. To use it, remove the old override and keep the same host port, for example `8080:3000`. A blank override also selects `3000`. The bundled `aio doctor` uses the configured internal API port. Verify `/health` and an authenticated request through the actual host port.

## License

The fastcrw-aio wrapper is MIT.

The upstream fastCRW engine and MCP server are AGPL-3.0. The repository keeps the upstream source reference and pinned version.

See the [upstream project](https://github.com/us/crw) for its licensing terms.

## Local diagnostics

The commands below require an image that includes `aio`. If the command is missing, use Docker's logs and the host's health endpoint. Do not install another build just to get diagnostics.

Run these commands in an Unraid terminal. Substitute your container name if you changed it.

```bash
docker exec fastcrw-aio aio version
docker exec fastcrw-aio aio config validate
docker exec fastcrw-aio aio doctor
docker exec fastcrw-aio aio diagnostics export > fastcrw-aio-diagnostics.json
```

The configuration check inspects settings and mount presence. Doctor also checks local listeners. A notice is advisory. An error returns a nonzero status. Use `aio doctor --json` for scripts. A listening port does not prove an end-to-end application request, and Docker volumes can be anonymous. Verify host mappings before recreating a container.

The export includes only fixed check names, outcomes and advice. It omits log contents, credentials, host paths and user files. Review the local JSON before sharing it. The command uploads nothing.
