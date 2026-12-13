#!/usr/bin/env bash
set -euo pipefail

tag=${1:?Expected a release tag}
if [[ ! $tag =~ ^v[0-9]+\.[0-9]+\.[0-9]+(-rc\.[0-9]+)?$ ]] ||
   [[ $(./fix-cs2-wayland --version) != "fix-cs2-wayland $tag" ]]; then
    echo "Expected a vX.Y.Z or vX.Y.Z-rc.N tag matching --version, got $tag" >&2
    exit 1
fi
sha256sum fix-cs2-wayland LICENSE > SHA256SUMS
sha256sum --check SHA256SUMS
