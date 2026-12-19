# Advanced FastCRW settings

For an existing instance, start with the [update guide](upgrading.md). Confirm your image includes the [source wrapper](../rootfs/etc/cont-init.d/01-crw-config.sh) before relying on its safeguards.

| Setting                   | How to use it                                                                                                                                                                                                                                                                                                                   |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| API port                  | Map an unused host port to container port `3000`. Keep `9222` private for LightPanda. For saved internal overrides see [older templates](../README.md#older-saved-templates).                                                                                                                                                   |
| `CRW_AUTH__API_KEYS`      | Enter strong, distinct keys separated by commas. A nonempty field with only spaces, commas or an empty JSON array stops startup. Clear it to use file settings. Each client sends one key in `Authorization: Bearer <key>`. With no configured keys, anyone who can reach the API can use it. Keep access on a trusted network. |
| `CRW_SEARCH__SEARXNG_URL` | Enter the reachable HTTP or HTTPS base URL for an external SearXNG service with JSON enabled. Container loopback cannot reach another container. Keep secrets out of this unmasked field.                                                                                                                                       |
| `CRW_RENDERER__MODE`      | Start with `auto`. Use `lightpanda` to require the bundled renderer or `none` for HTTP only. The `chrome` and `playwright` modes require their own configured CDP endpoints. This build lacks Camoufox support.                                                                                                                 |
| `CRW_MEM_LIMIT`           | Legacy template field with default `2g`. Enforce resource limits in Docker and measure your workload. The field alone sets no container limit.                                                                                                                                                                                  |
| Research                  | OpenAlex and Semantic Scholar fields are optional. Keep keys and contact details out of logs and reports.                                                                                                                                                                                                                       |

## Custom settings

Use separate writable mounts for `/config` and `/data`. In the source wrapper, startup creates `/config/aio/crw-runtime.toml` if missing and leaves a matching copy intact. A differing file can contain local settings. If startup stops, preserve it and compare it privately with [the bundle](../config.docker.toml) for the exact target version. Check for symlinks, unreadable files or another writer first. Never overwrite or delete an original to make the service start.

On a verified, isolated restore, choose one of these options. A custom file replaces the AIO settings layer. Keep `sandbox = true` under `[document]` in the full bundle and check for conflicting environment overrides. A partial TOML file can leave document parsing without the AIO sandbox.

- **Keep custom settings.** Start with the target bundle in a separate file, for example `/config/custom.toml`. Reconcile your changes and keep the loopback renderer address. Ensure `appuser` can read that file and traverse its parent directories. In the container editor, add a Variable named `CRW_CONFIG` with the absolute **container** path to this file, including its extension. An extensionless lookup may need the exact filename before updating. A missing, empty, comment-only or unreadable file stops startup. The server checks TOML syntax. Keep error output private because a parse error can include your settings. This selects upstream's TOML loader and bypasses creation of the wrapper file. Check any saved relative paths since the server starts in `/app`.
- **Accept bundled settings.** Only after checking the differences, move the divergent file on the stopped test copy to a new private location outside the mounts. Leave `CRW_CONFIG` unset. Start and verify the new configuration before repeating with your production copy.

Nonempty environment overrides take precedence for the matching setting. Blank template fields for API keys, renderer and search options leave TOML values in effect in the source wrapper. Review both sources. The native `search_backend_url` setting takes priority over `searxng_url` even if the former is empty. Check `CRW_SEARCH__SEARCH_BACKEND_URL` and custom TOML if the saved SearXNG URL appears to be ignored.

If you configured SearXNG only in TOML, `aio doctor` can show a `search-configured` notice because it checks the environment variable. Confirm the service with an authenticated search and check the actual result. Leave the template field blank if you want to keep using the file setting.

## API compatibility

For an older installation, run a sample of your actual client requests against a restored copy. Check each result, including errors inside successful HTTP responses. Compare batch pagination, crawl failures, mapped paths, MCP output and any extraction schemas you supply. Clients should tolerate added page metadata and distinguish a blocked or empty page from a timeout.

Check the engine version returned by `/health`. The features below depend on the image you install.

- [v0.57.0](https://github.com/fastcrw/crw/releases/tag/v0.57.0) can return additional page metadata and different connection errors. Check redirects and domain filters used by existing jobs.
- [v0.58.0](https://github.com/fastcrw/crw/releases/tag/v0.58.0) adds network capture. It needs a Chrome-capable renderer. The bundled LightPanda cannot provide network capture or screenshots.
- [v0.59.0](https://github.com/fastcrw/crw/releases/tag/v0.59.0) validates screenshot options on native v1 requests and adds `emails` and `phoneNumbers` to v1 scraping. Those formats can include details from headers and footers even with main-content filtering. Keep them out of v2 requests.

For v0.59.0 searches with a start date, FastCRW may also send SearXNG a [rolling time range](https://github.com/fastcrw/crw/blob/v0.59.0/crates/crw-search/src/params.rs#L181-L196). If a dated query returns no results, compare it with the same query without dates and check which engines support time ranges. Results with missing or relative dates can remain. Check dates in the client if your workflow needs a strict cutoff.

For images based on [upstream v0.57.0](https://github.com/fastcrw/crw/blob/v0.57.0/crates/crw-server/src/app.rs), use `/firecrawl/v1/` or `/firecrawl/v2/` for new Firecrawl-compatible integrations. Root `/v1/` is the native API. Root `/v2/` is a deprecated alias. Check existing client responses and error handling before switching paths. MCP remains at `/mcp`.

With API keys configured, that version requires a valid Bearer token for MCP, API, metrics and admin requests. Health, readiness and OpenAPI routes stay public. Verify a protected request with each key and test rejection with a missing or invalid key. A successful `/health` request alone cannot verify authentication.

When search is configured, [v0.57.0](https://github.com/fastcrw/crw/blob/v0.57.0/crates/crw-server/src/main.rs) probes the SearXNG origin at `/healthz` on startup and by default downloads a [phishing-domain list](https://github.com/fastcrw/crw/blob/v0.57.0/crates/crw-core/src/config.rs) from `raw.githubusercontent.com` at startup and hourly. Review outbound network access and test a real JSON query. If static scraping works but JavaScript fails, check renderer health and memory. If Docker reports healthy but clients fail, compare the internal listener, container port, host mapping and client address.

## Renderer connections

The source wrapper pins LightPanda 1.0.4 to match [FastCRW's renderer](https://github.com/fastcrw/crw/blob/v0.57.0/docker-compose.yml). It turns off LightPanda usage telemetry, removes the three template key variables from the renderer process and binds its control port to loopback. The API still receives your configured keys. Both services run under the same account, so keep access to the container and its settings private.

LightPanda refuses private and reserved destinations by default. Pages that depend on private resources may render differently. External SearXNG connections originate in the API service and can use your local service. Never set `CRW_ALLOW_LOOPBACK_FOR_TESTS` on an installation. A value of `1` disables the renderer restrictions and relaxes upstream address checks for isolated test fixtures.
