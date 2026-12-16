# Advanced FastCRW settings

For an existing instance, start with [the update guide](upgrading.md). A saved template may have an older field set. Verify the running image before relying on behavior described in the source tree.

| Setting                   | How to use it                                                                                                                                     |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| API port                  | Map an unused host port to container port `3000`. Use the host port in clients. Keep `9222` private for LightPanda.                               |
| `CRW_AUTH__API_KEYS`      | Supply comma-separated keys to gate API access. Verify an allowed request and a rejected request. Keep the service on a trusted network.          |
| `CRW_SEARCH__SEARXNG_URL` | Supply a reachable HTTP or HTTPS SearXNG endpoint with JSON enabled for search and research. Container loopback does not reach another container. |
| `CRW_RENDERER__MODE`      | Start with `auto`. LightPanda is bundled. Selecting an external browser requires a working browser endpoint.                                      |
| `CRW_MEM_LIMIT`           | Default `2g`. Check container memory and the specific render workload before raising it.                                                          |
| Research                  | OpenAlex and Semantic Scholar fields are optional. Keep keys and contact details out of logs and reports.                                         |

Use separate writable mounts for `/config` and `/data`. Bootstrap regenerates `/config/aio/crw-runtime.toml`. Keep durable settings in the saved configuration. For a nonstandard internal listener or legacy engine lists, read [older saved templates](../README.md#older-saved-templates) before editing.

If search alone fails, verify the SearXNG URL and JSON access from the container network. If a simple scrape works but JavaScript fails, check renderer health and memory. If Docker reports healthy but clients fail, compare the internal listener, container port, host mapping and client address.
