#!/command/with-contenv bash
# shellcheck shell=bash
set -euo pipefail

# =============================================================================
# crw-config: validate environment and materialize the crw-server runtime config
#
# crw-server loads config.default.toml, then the file named by $CRW_CONFIG, then
# applies CRW_* env overrides on top (env always wins). The bundled
# config.docker.toml is already AIO-tailored: it points LightPanda at the
# in-container instance (ws://127.0.0.1:9222/) and leaves SearXNG unset so the
# operator supplies it via CRW_SEARCH__SEARXNG_URL. The rewrite below is a
# defensive fallback for the case where an operator mounts a docker-compose
# config that still targets the compose hostname `lightpanda`; in that single
# case we rewrite it to the in-container instance. A failed validation aborts
# startup (s6 stage2 fails fast).
#
# Internal path overrides (AIO_* prefix, never read by crw-server) let the
# non-integration tests exercise this script without a container.
# =============================================================================

# --- Validate environment ---------------------------------------------------
# Older templates passed array settings as strings. Only their exact defaults
# (or blank fields) can safely fall back to the bundled lists. Validate before
# touching retained configuration. The service drops them after with-contenv.
if [[ -n ${CRW_SEARCH__GITHUB_ENGINES-} && ${CRW_SEARCH__GITHUB_ENGINES} != github ]] ||
	[[ -n ${CRW_SEARCH__RESEARCH_ENGINES-} && ${CRW_SEARCH__RESEARCH_ENGINES} != 'arxiv,crossref,google scholar,semantic scholar' ]]; then
	echo "[crw-config] ERROR: Unsupported saved search engine setting. Back up your settings, then remove CRW_SEARCH__GITHUB_ENGINES and CRW_SEARCH__RESEARCH_ENGINES to use defaults." >&2
	exit 1
fi

# Keep this check in sync with Docker HEALTHCHECK. LightPanda owns 9222.
port="${CRW_SERVER__PORT:-3000}"
if ! [[ ${port} =~ ^[1-9][0-9]{0,4}$ ]] || ((port > 65535 || port == 9222)); then
	echo "[crw-config] ERROR: CRW_SERVER__PORT is not a valid port. Use 1-65535 without leading zeros, excluding 9222, or remove the field for port 3000." >&2
	exit 1
fi

# CRW_RENDERER__MODE must be a known renderer mode when set.
if [[ -n ${CRW_RENDERER__MODE-} ]]; then
	case "${CRW_RENDERER__MODE}" in
	auto | lightpanda | playwright | chrome | camoufox | none) ;;
	*)
		echo "[crw-config] ERROR: CRW_RENDERER__MODE='${CRW_RENDERER__MODE}' is not a valid renderer mode (auto|lightpanda|playwright|chrome|camoufox|none)." >&2
		exit 1
		;;
	esac
fi

# CRW_SEARCH__SEARXNG_URL must be an http(s) URL when set.
if [[ -n ${CRW_SEARCH__SEARXNG_URL-} ]]; then
	case "${CRW_SEARCH__SEARXNG_URL}" in
	http://* | https://*) ;;
	*)
		echo "[crw-config] ERROR: CRW_SEARCH__SEARXNG_URL='${CRW_SEARCH__SEARXNG_URL}' must be an http(s) URL." >&2
		exit 1
		;;
	esac
fi

# --- Write runtime config ---------------------------------------------------
CONFIG_SRC="${AIO_CRW_CONFIG_SRC:-/app/config.docker.toml}"
RUNTIME_CONFIG="${AIO_CRW_RUNTIME_CONFIG:-/config/aio/crw-runtime.toml}"
mkdir -p "$(dirname "${RUNTIME_CONFIG}")"

if [[ -f ${CONFIG_SRC} ]]; then
	# Avoid incompatible GNU/BSD sed -i syntax. Replace only after success.
	if [[ -e ${RUNTIME_CONFIG} && ${CONFIG_SRC} -ef ${RUNTIME_CONFIG} ]]; then
		echo "[crw-config] Config source and runtime file must differ." >&2
		exit 1
	fi
	tmp_config="$(mktemp "${RUNTIME_CONFIG}.XXXXXX")"
	trap 'rm -f -- "${tmp_config}"' EXIT
	sed 's#ws://lightpanda:9222/#ws://127.0.0.1:9222/#g' "${CONFIG_SRC}" >"${tmp_config}"
	mv -f -- "${tmp_config}" "${RUNTIME_CONFIG}"
	trap - EXIT
else
	# No bundled docker config; write a minimal runtime config.
	cat >"${RUNTIME_CONFIG}" <<'EOF'
[renderer.lightpanda]
ws_url = "ws://127.0.0.1:9222/"
EOF
fi

chown root:appuser /config/aio "${RUNTIME_CONFIG}" 2>/dev/null || true
chmod 750 "$(dirname "${RUNTIME_CONFIG}")"
chmod 640 "${RUNTIME_CONFIG}"

echo "[crw-config] Runtime config written to ${RUNTIME_CONFIG}."
