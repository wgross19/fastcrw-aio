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

# Mirror the whitespace accepted by Rust str::trim(), including nonbreaking
# spaces pasted into saved fields. Compare a temporary copy only. Bash 3.2
# and the minimal runtime do not share Unicode escapes or locale tables.
validate_key_override() {
	local LC_ALL=C
	local probe="${CRW_AUTH__API_KEYS-}" space
	for space in $'\xc2\x85' $'\xc2\xa0' $'\xe1\x9a\x80' \
		$'\xe2\x80\x80' $'\xe2\x80\x81' $'\xe2\x80\x82' $'\xe2\x80\x83' \
		$'\xe2\x80\x84' $'\xe2\x80\x85' $'\xe2\x80\x86' $'\xe2\x80\x87' \
		$'\xe2\x80\x88' $'\xe2\x80\x89' $'\xe2\x80\x8a' $'\xe2\x80\xa8' \
		$'\xe2\x80\xa9' $'\xe2\x80\xaf' $'\xe2\x81\x9f' $'\xe3\x80\x80'; do
		probe="${probe//"${space}"/ }"
	done
	if [[ ${probe} =~ ^[[:space:],]+$ || ${probe} =~ ^[[:space:]]*\[[[:space:]]*\][[:space:]]*$ ]]; then
		echo "[crw-config] CRW_AUTH__API_KEYS contains no keys. Restore the saved keys or clear the field to use file settings." >&2
		exit 1
	fi
}
validate_key_override

# Keep this check in sync with Docker HEALTHCHECK. LightPanda owns 9222.
port="${CRW_SERVER__PORT:-3000}"
if ! [[ ${port} =~ ^[1-9][0-9]{0,4}$ ]] || ((port > 65535 || port == 9222)); then
	echo "[crw-config] ERROR: CRW_SERVER__PORT is not a valid port. Use 1-65535 without leading zeros, excluding 9222, or remove the field for port 3000." >&2
	exit 1
fi

# CRW_RENDERER__MODE must be a known renderer mode when set.
if [[ -n ${CRW_RENDERER__MODE-} ]]; then
	case "${CRW_RENDERER__MODE}" in
	auto | lightpanda | playwright | chrome | none) ;;
	*)
		echo "[crw-config] ERROR: CRW_RENDERER__MODE is not a valid renderer mode for this build (auto|lightpanda|playwright|chrome|none)." >&2
		exit 1
		;;
	esac
fi

# CRW_SEARCH__SEARXNG_URL must be an http(s) URL when set.
if [[ -n ${CRW_SEARCH__SEARXNG_URL-} ]]; then
	case "${CRW_SEARCH__SEARXNG_URL}" in
	http://?* | https://?*) ;;
	*)
		echo "[crw-config] ERROR: CRW_SEARCH__SEARXNG_URL must be an http(s) URL." >&2
		exit 1
		;;
	esac
fi

# --- Seed the runtime file once ---------------------------------------------
CONFIG_SRC="${AIO_CRW_CONFIG_SRC:-/app/config.docker.toml}"
RUNTIME_CONFIG="${AIO_CRW_RUNTIME_CONFIG:-/config/aio/crw-runtime.toml}"

# The server resolves relative names in /app. Never seed or modify a custom
# file. Require readable content, leaving syntax and settings to crw-server.
if [[ -n ${CRW_CONFIG-} && ${CRW_CONFIG} != "${RUNTIME_CONFIG}" ]]; then
	if [[ ${CRW_CONFIG} != /* ]]; then
		cd /app
	fi
	if [[ ! -f ${CRW_CONFIG} || ! -s ${CRW_CONFIG} ]] ||
		! /command/s6-setuidgid appuser /usr/bin/grep -q '^[[:space:]]*[^[:space:]#]' -- "${CRW_CONFIG}" 2>/dev/null; then
		echo "[crw-config] CRW_CONFIG must point to a readable file containing settings. Preserve your copy and check the upgrade guide." >&2
		exit 1
	fi
	exit 0
fi

config_dir="$(dirname "${RUNTIME_CONFIG}")"
if [[ ! -s ${CONFIG_SRC} || ! -f ${CONFIG_SRC} || ${CONFIG_SRC} -ef ${RUNTIME_CONFIG} ]]; then
	echo "[crw-config] Missing, empty or conflicting configuration source. Check the image and mappings." >&2
	exit 1
fi
if [[ -L ${config_dir} || -L ${RUNTIME_CONFIG} || (-e ${RUNTIME_CONFIG} && ! -f ${RUNTIME_CONFIG}) ]]; then
	echo "[crw-config] Unsafe runtime path. Preserve the original and check the configuration mapping." >&2
	exit 1
fi

renderer_substitution='s#ws://lightpanda:9222/#ws://127.0.0.1:9222/#g'

# Root can read a file even when the API service cannot traverse its parent.
require_access() {
	if ! /command/s6-setuidgid appuser /usr/bin/test "$1" "$2"; then
		echo "[crw-config] appuser cannot access runtime settings. Preserve the original permissions and check the upgrade guide." >&2
		exit 1
	fi
}

# The shipped images generated the same defaults. Preserve all retained
# metadata. A different file may contain credentials or local edits.
if [[ -f ${RUNTIME_CONFIG} ]]; then
	require_access -r "${RUNTIME_CONFIG}"
	if ! sed "${renderer_substitution}" "${CONFIG_SRC}" | cmp -s - "${RUNTIME_CONFIG}"; then
		echo "[crw-config] Retained runtime configuration differs. Back it up and review the upgrade guide before choosing CRW_CONFIG or bundled defaults." >&2
		exit 1
	fi
	exit 0
fi

if [[ ! -d ${config_dir} ]]; then
	staged_dir="$(mktemp -d "${config_dir}.XXXXXX")"
	trap 'rmdir -- "${staged_dir}"' EXIT
	chown root:appuser "${staged_dir}"
	chmod 750 "${staged_dir}"
	mv -nT -- "${staged_dir}" "${config_dir}"
	[[ ! -d ${staged_dir} ]] || exit 1
	trap - EXIT
fi
require_access -x "${config_dir}"
tmp_config="$(mktemp "${RUNTIME_CONFIG}.XXXXXX")"
trap 'rm -f -- "${tmp_config}"' EXIT
sed "${renderer_substitution}" "${CONFIG_SRC}" >"${tmp_config}"
chown root:appuser "${tmp_config}"
chmod 640 "${tmp_config}"
require_access -r "${tmp_config}"
mv -nT -- "${tmp_config}" "${RUNTIME_CONFIG}"
if [[ -e ${tmp_config} ]]; then
	echo "[crw-config] Runtime file appeared during initialization. Check for another writer." >&2
	exit 1
fi
trap - EXIT
echo "[crw-config] Created initial runtime configuration."
