# Maintaining FastCRW

Begin with the [installation guide](../README.md), [existing installations](upgrading.md) and [settings](power-user.md). This package ships one AMD64 image and one Unraid template. There is no bundled database, external renderer or SearXNG instance to configure in the image.

## When changing configuration

1. Compare [the source XML](../fastcrw-aio.xml) with [Community Applications](https://github.com/wgross19/awesome-unraid/blob/main/fastcrw-aio.xml). A v2 template needs actual `Config Type="Path"` entries for `/config` and `/data`. Earlier releases could leave these as anonymous volumes.
2. Validate saved fields before [bootstrap](../rootfs/etc/cont-init.d/01-crw-config.sh) creates a missing runtime file. Preserve existing files and test [custom settings](power-user.md#custom-settings). Ensure the [server](../rootfs/etc/services.d/crw-server/run), [health check](../Dockerfile) and diagnostics use the same internal listener. Keep LightPanda on loopback.
3. Update the [saved settings tests](../tests/test_saved_settings.py), [XML tests](../tests/test_fastcrw_xml.py) and [integration tests](../tests/integration). Check the actual host mapping, both valid keys, one rejected request, search, JavaScript rendering and persistence after recreation. A health response alone cannot prove these.
4. Document defaults, limitations and recovery in the user guides. Follow the [release checklist](release-checklist.md) before changing the catalog.
