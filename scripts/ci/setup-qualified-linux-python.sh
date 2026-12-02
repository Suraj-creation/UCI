#!/usr/bin/env bash
set -euo pipefail

# Linux system Python can load a SQLite older than the canonical store supports.
case "$1" in
  3.11) version=3.11.18; sha=ac0b758b6ae4ba1cb87f7091eb6bb17c9a383a9bcdb5c18493cdd4f34e35ae8c ;;
  3.12) version=3.12.16; sha=c2f87d4b4e8db3abddb0f116c6ccfc503d0cbdbb9ee8faacddad1b679ec12e99 ;;
  3.13) version=3.13.18; sha=50c774f6674740739f791c05a9177ed03e2fe02abebda9bca3512eb7309b37cc ;;
  3.14) version=3.14.10; sha=3fe0d7c0538eb5d190c34582992d26230532551355cbd789fabc6591621cfc07 ;;
  *) echo "Unsupported CI Python minor: $1" >&2; exit 2 ;;
esac
release=20261110
archive="cpython-${version}+${release}-x86_64-unknown-linux-gnu-install_only.tar.gz"
target=$(mktemp -d "$RUNNER_TEMP/qualified-python.XXXXXX")
curl --fail --location --silent --show-error --retry 2 --connect-timeout 15 --max-time 180 \
  "https://github.com/astral-sh/python-build-standalone/releases/download/$release/$archive" \
  --output "$target/$archive"
printf '%s  %s\n' "$sha" "$target/$archive" | sha256sum --check
tar -xzf "$target/$archive" -C "$target"
"$target/python/bin/python3" -c 'import sqlite3, sys; print(sys.version, sqlite3.sqlite_version); assert sqlite3.sqlite_version_info >= (3, 51, 3)'
echo "$target/python/bin" >> "$GITHUB_PATH"
