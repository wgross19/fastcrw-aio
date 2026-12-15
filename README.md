# fastcrw-aio

![fastcrw](assets/fastcrw-banner.png)

[fastCRW](https://github.com/us/crw) as one Unraid container. fastCRW is a Rust-native, Firecrawl-compatible search, scrape, crawl, map, and extract backend.

`fastcrw-aio` runs one s6-supervised image:

- `crw-server` on port `3000`
- Bundled LightPanda on internal port `9222`
- External SearXNG for Search and Research
- No bundled LLM. Hermes is the summary and answer layer.

Point Hermes or any Firecrawl SDK at `http://<lan>:3000`.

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

There is no web UI. The published port serves the REST API only.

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

1. Install the `fastcrw-aio` Unraid template.
2. Set `CRW_SEARCH__SEARXNG_URL` for Search and Research.
3. Leave the default port and memory values unless you need custom limits.
4. Apply the template.
5. Wait for `/health`.
6. Point Hermes at `http://<lan>:3000`.

The container regenerates `/config/aio/crw-runtime.toml` on startup. Set options in the template. Each instance should have its own writable directories.

| Container path | Default host directory |
|---|---|
| `/config` | `/mnt/user/appdata/fastcrw-aio/config` |
| `/data` | `/mnt/user/appdata/fastcrw-aio/data` |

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
- Upstream: `us/crw` `v0.33.0` at `bcf64392`
- Published rolling tags: `latest` and the commit SHA tag
- Platform: `linux/amd64`

## Configuration

Core fields:

- `CRW_SEARCH__SEARXNG_URL`, external SearXNG URL (e.g. `http://192.168.1.100:8080`)
- `CRW_RENDERER__MODE`, default `auto`

The internal API port is pinned to `3000` in the image (`CRW_SERVER__PORT`
is set in the Dockerfile). The published host port is the only port knob;
change it in the Unraid template's API Port field. `CRW_MEM_LIMIT` (default
`2g`) is an advanced, hidden field.

Advanced fields are optional and hidden in the Unraid template.

LightPanda is the default JavaScript renderer. Chrome is not bundled. An external Chrome CDP endpoint remains optional.

## Existing Compose stack

This image does not replace `/docker-compose/fastcrw` automatically.

Keep the existing Compose stack until a separate migration decision is approved.

## Upgrades

Upgrades are review-gated and automated, not silent:

1. The aio-fleet control plane watches `us/crw` for new stable tags.
2. On a new tag it opens a PR that updates `CRW_VERSION` and the `CRW_TARBALL_SHA256` pin together. The archive sha256 is recomputed at PR time and verified by the PR's own build (`sha256sum -c` fails closed on mismatch). The PR body inlines the upstream release notes.
3. You review and merge that one PR. Merging publishes the new image and syncs the catalog. No manual Dockerfile edits.

The sha pin verifies integrity in transit, not upstream authenticity: the hash is computed from the same archive the build consumes. Authenticity comes from reviewing the upstream release notes in the PR before merging.

## License

The fastcrw-aio wrapper is MIT.

The upstream fastCRW engine and MCP server are AGPL-3.0. The repository keeps the upstream source reference and pinned version.

See `LICENSE` and the upstream `us/crw` license for the applicable terms.

## Local diagnostics

Run these commands in an Unraid terminal. Substitute your container name if you changed it.

```bash
docker exec fastcrw-aio aio version
docker exec fastcrw-aio aio config validate
docker exec fastcrw-aio aio doctor
docker exec fastcrw-aio aio diagnostics export > fastcrw-aio-diagnostics.json
```

The configuration check inspects settings and mount presence. Doctor also checks local listeners. A notice is advisory. An error returns a nonzero status. Use `aio doctor --json` for scripts. A listening port does not prove an end-to-end application request, and Docker volumes can be anonymous. Verify host mappings before recreating a container.

The export includes only fixed check names, outcomes and advice. It omits log contents, credentials, host paths and user files. Review the local JSON before sharing it. The command uploads nothing.
