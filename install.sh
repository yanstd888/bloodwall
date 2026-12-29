#!/bin/sh
# bloodwall installer (Linux/macOS).
#
# Downloads a release binary plus SHA256SUMS.txt from
# github.com/yanstd888/bloodwall, verifies the checksum, and
# installs the binary as "bloodwall" in ~/.local/bin (override
# with BLOODWALL_INSTALL_DIR). A checksum mismatch is a hard
# failure: nothing is installed.
#
# Usage:
#   sh install.sh [--init] [VERSION]
#   BLOODWALL_VERSION=v0.3.0 sh install.sh
#
# VERSION defaults to the latest release. --init also runs
# "bloodwall init" and "bloodwall doctor" after installing;
# without it the script only prints those next steps.
#
# Read this script before piping it into a shell. That advice
# applies to every installer, including this one.
set -eu

REPO="yanstd888/bloodwall"
VERSION="${BLOODWALL_VERSION:-}"
INSTALL_DIR="${BLOODWALL_INSTALL_DIR:-$HOME/.local/bin}"
RUN_INIT=0

for arg in "$@"; do
  case "$arg" in
    --init) RUN_INIT=1 ;;
    --help|-h)
      echo "usage: sh install.sh [--init] [VERSION]"
      echo "  VERSION like v0.3.0; default: latest release"
      echo "  BLOODWALL_INSTALL_DIR overrides ~/.local/bin"
      exit 0
      ;;
    v*) VERSION="$arg" ;;
    *)
      echo "install.sh: unknown argument: $arg" >&2
      exit 2
      ;;
  esac
done

# Destination sanity, before any download: an install dir that
# exists as a non-directory, or a destination that is itself a
# directory, can never receive the binary. Without this check
# the final mv would silently install *inside* that directory
# ($INSTALL_DIR/bloodwall/bloodwall) and still print success.
if [ -e "$INSTALL_DIR" ] && [ ! -d "$INSTALL_DIR" ]; then
  echo "install.sh: BLOODWALL_INSTALL_DIR '$INSTALL_DIR' exists and is not a directory; refusing" >&2
  exit 1
fi
if [ -d "$INSTALL_DIR/bloodwall" ]; then
  echo "install.sh: destination '$INSTALL_DIR/bloodwall' is a directory; refusing to install inside it" >&2
  echo "move or remove that directory, or set BLOODWALL_INSTALL_DIR elsewhere" >&2
  exit 1
fi

os="$(uname -s)"
arch="$(uname -m)"
case "$os/$arch" in
  Linux/x86_64)          label="linux-x86_64" ;;
  Linux/aarch64|Linux/arm64) label="linux-arm64" ;;
  Darwin/arm64)          label="macos-arm64" ;;
  *)
    echo "install.sh: no bloodwall binary for $os/$arch" >&2
    echo "supported: Linux x86_64/arm64, macOS arm64; Windows uses install.ps1" >&2
    exit 1
    ;;
esac

# Strict version shape, same as install.ps1: the string goes
# into a URL and a filename, so nothing else is accepted,
# including via BLOODWALL_VERSION.
validate_version() {
  case "$1" in
    v[0-9]*.[0-9]*.[0-9]*)
      rest="${1#v}"
      case "$rest" in
        *[!0-9.]*|*..*|.*|*.) return 1 ;;
      esac
      # exactly two dots
      dots="$(printf %s "$rest" | tr -cd . | wc -c)"
      [ "$dots" -eq 2 ] ;;
    *) return 1 ;;
  esac
}
if [ -n "$VERSION" ] && ! validate_version "$VERSION"; then
  echo "install.sh: invalid version '$VERSION' (expected vX.Y.Z)" >&2
  exit 2
fi

if [ -z "$VERSION" ]; then
  # Resolve "latest" from the redirect, no API token needed.
  latest_url="$(curl --proto '=https' --proto-redir '=https' -fsSLI -o /dev/null -w '%{url_effective}' \
    "https://github.com/$REPO/releases/latest")"
  VERSION="${latest_url##*/}"
  if ! validate_version "$VERSION"; then
    echo "install.sh: could not resolve latest release ($latest_url)" >&2
    exit 1
  fi
fi

asset="bloodwall-$VERSION-$label"
base="https://github.com/$REPO/releases/download/$VERSION"

tmp="$(mktemp -d)"
staging=""
trap 'rm -rf "$tmp"; [ -z "$staging" ] || rm -rf "$staging"' EXIT INT TERM

echo "downloading $asset ($VERSION)"
curl --proto '=https' --proto-redir '=https' -fsSL -o "$tmp/$asset" "$base/$asset"
curl --proto '=https' --proto-redir '=https' -fsSL -o "$tmp/SHA256SUMS.txt" "$base/SHA256SUMS.txt"

# Verify before anything touches the install dir.
# Duplicate entries for the asset are refused, not last-wins.
expected="$(awk -v a="$asset" '$2 == a {print $1}' "$tmp/SHA256SUMS.txt")"
case "$expected" in
  *"
"*)
    echo "install.sh: duplicate $asset entries in SHA256SUMS.txt; refusing" >&2
    exit 1 ;;
esac
if [ -z "$expected" ]; then
  echo "install.sh: $asset not listed in SHA256SUMS.txt; refusing" >&2
  exit 1
fi
if command -v sha256sum >/dev/null 2>&1; then
  actual="$(sha256sum "$tmp/$asset" | awk '{print $1}')"
else
  actual="$(shasum -a 256 "$tmp/$asset" | awk '{print $1}')"
fi
if [ "$actual" != "$expected" ]; then
  echo "install.sh: CHECKSUM MISMATCH for $asset" >&2
  echo "  expected $expected" >&2
  echo "  actual   $actual" >&2
  echo "nothing installed" >&2
  exit 1
fi
echo "checksum ok"

mkdir -p "$INSTALL_DIR"
# Stage inside the install directory under the final name and
# check the version report there, so a wrong or broken
# download never replaces a working bloodwall. The final move
# is a same-filesystem rename; if the check fails, the old
# install is still intact and nothing was installed.
staging="$(mktemp -d "$INSTALL_DIR/.bloodwall-staging-XXXXXX")"
chmod +x "$tmp/$asset"
mv "$tmp/$asset" "$staging/bloodwall"
if ! reported="$("$staging/bloodwall" version)"; then
  echo "install.sh: downloaded binary failed to report its version; nothing installed" >&2
  exit 1
fi
echo "$reported"
case "$reported" in
  "bloodwall ${VERSION#v} (ruleset "*) ;;
  *)
    echo "install.sh: downloaded binary reports '$reported', expected ${VERSION#v}; nothing installed" >&2
    exit 1 ;;
esac
# Re-check at the point of no return: the destination may
# have become a directory since the early check.
if [ -d "$INSTALL_DIR/bloodwall" ]; then
  echo "install.sh: destination '$INSTALL_DIR/bloodwall' is a directory; refusing to install inside it" >&2
  exit 1
fi
mv "$staging/bloodwall" "$INSTALL_DIR/bloodwall"
rmdir "$staging"
staging=""
echo "installed $INSTALL_DIR/bloodwall"

case ":$PATH:" in
  *":$INSTALL_DIR:"*) ;;
  *)
    echo "note: $INSTALL_DIR is not on your PATH yet; add it, e.g.:"
    echo "  export PATH=\"$INSTALL_DIR:\$PATH\""
    ;;
esac

if [ "$RUN_INIT" -eq 1 ]; then
  "$INSTALL_DIR/bloodwall" init
  "$INSTALL_DIR/bloodwall" doctor
else
  echo "next steps:"
  echo "  bloodwall init    # merge hooks into Claude Code settings (backup made)"
  echo "  bloodwall doctor  # read-only wiring check"
fi
